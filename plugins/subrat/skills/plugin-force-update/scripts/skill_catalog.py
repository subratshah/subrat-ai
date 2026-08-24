#!/usr/bin/env python3
"""Plan, apply, and roll back the shared cross-host skill catalog safely."""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

MANIFEST_NAME = "subrat-skill-catalog.json"
MANIFEST_VERSION = 2
LEGACY_MANIFEST_NAMES = (".skill-catalog-manifest-v2.json", ".skill-catalog-manifest.json")
WHOLE_DIRECTORY_HOSTS = ("codex", "copilot", "cursor")
ALL_HOSTS = ("claude",) + WHOLE_DIRECTORY_HOSTS
InventoryRunner = Callable[[Sequence[str]], str]


class CatalogError(RuntimeError):
    """Base error for safe, user-visible catalog failures."""


class StateChangedError(CatalogError):
    """Raised when state no longer matches an approved plan."""


class BootstrapError(CatalogError):
    """Raised when transactional migration cannot complete."""


@dataclasses.dataclass(frozen=True)
class SkillSource:
    plugin_id: str
    plugin: str
    marketplace: str
    skill: str
    relative_path: str
    path: Path
    fingerprint: str


@dataclasses.dataclass(frozen=True)
class Discovery:
    skills: tuple[SkillSource, ...]
    preserve_plugin_ids: frozenset[str] = frozenset()
    preserve_all_managed: bool = False
    warnings: tuple[str, ...] = ()
    inventory_fingerprint: str = ""
    source_ambiguities: Mapping[str, tuple[str, ...]] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass(frozen=True)
class Delta:
    action: str
    target: str
    name: str
    source: str | None = None
    detail: str = ""


@dataclasses.dataclass(frozen=True)
class Plan:
    fingerprint: str
    deltas: tuple[Delta, ...]
    desired: Mapping[str, Mapping[str, Any]]
    preserved: Mapping[str, Mapping[str, Any]]
    adoptions: Mapping[str, Mapping[str, str]]
    bootstrap_required: bool
    inventory_fingerprint: str = ""
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "fingerprint": self.fingerprint,
            "bootstrap_required": self.bootstrap_required,
            "inventory_fingerprint": self.inventory_fingerprint,
            "warnings": list(self.warnings),
            "adoptions": {name: dict(value) for name, value in self.adoptions.items()},
            "deltas": [dataclasses.asdict(item) for item in self.deltas],
            "desired": {name: dict(value) for name, value in self.desired.items()},
            "preserved": {name: dict(value) for name, value in self.preserved.items()},
        }


@dataclasses.dataclass(frozen=True)
class ApplyResult:
    applied: tuple[Delta, ...]
    failed: tuple[tuple[Delta, str], ...]
    backup_id: str | None = None


@dataclasses.dataclass(frozen=True)
class RollbackPlan:
    backup_id: str
    fingerprint: str
    summary: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "backup_id": self.backup_id,
            "fingerprint": self.fingerprint,
            "summary": dict(self.summary),
        }


@dataclasses.dataclass(frozen=True)
class CatalogPaths:
    home: Path

    @property
    def central(self) -> Path:
        return self.home / ".agents" / "skills"

    @property
    def manifest(self) -> Path:
        return self.home / ".agents" / MANIFEST_NAME

    @property
    def backup_root(self) -> Path:
        return self.home / ".agents" / "backups" / "skill-catalog"

    def host_skills(self, host: str) -> Path:
        return self.home / f".{host}" / "skills"

    def legacy_manifests(self) -> tuple[Path, ...]:
        return tuple(self.central / name for name in LEGACY_MANIFEST_NAMES)


def _json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_fingerprint(path: Path) -> str:
    resolved = path.resolve(strict=True)
    return hashlib.sha256(
        f"{resolved}\0{_hash_file(resolved / 'SKILL.md')}".encode("utf-8")
    ).hexdigest()


def _plugin_parts(plugin_id: str) -> tuple[str, str]:
    if "@" in plugin_id:
        plugin, marketplace = plugin_id.rsplit("@", 1)
        return plugin, marketplace
    return plugin_id, "local"


def _default_inventory_runner(command: Sequence[str]) -> str:
    completed = subprocess.run(command, text=True, capture_output=True, check=True)
    return completed.stdout


def _inventory_records(document: Any) -> list[Mapping[str, Any]]:
    if isinstance(document, list):
        records = document
    elif isinstance(document, dict):
        candidate = document.get("plugins", document.get("installedPlugins", []))
        if isinstance(candidate, dict):
            records = [dict(value, id=key) if isinstance(value, dict) else {} for key, value in candidate.items()]
        elif isinstance(candidate, list):
            records = candidate
        else:
            records = []
    else:
        records = []
    return [record for record in records if isinstance(record, dict)]


def _runtime_inventory(
    runner: InventoryRunner,
) -> tuple[list[tuple[str, Path]], dict[str, tuple[str, ...]], str]:
    raw = runner(("claude", "plugin", "list", "--json"))
    document = json.loads(raw)
    paths_by_plugin: dict[str, set[Path]] = {}
    for record in _inventory_records(document):
        plugin_id = record.get("id")
        install_path = record.get("installPath")
        if record.get("enabled") is True and isinstance(plugin_id, str) and isinstance(install_path, str):
            resolved = Path(install_path).expanduser().resolve(strict=False)
            paths_by_plugin.setdefault(plugin_id, set()).add(resolved)

    enabled: list[tuple[str, Path]] = []
    ambiguities: dict[str, tuple[str, ...]] = {}
    for plugin_id, paths in sorted(paths_by_plugin.items()):
        if len(paths) == 1:
            enabled.append((plugin_id, next(iter(paths))))
        else:
            ambiguities[plugin_id] = tuple(sorted(str(path) for path in paths))
    canonical = json.dumps(
        [
            {"id": plugin_id, "installPaths": sorted(str(path) for path in paths)}
            for plugin_id, paths in sorted(paths_by_plugin.items())
        ],
        sort_keys=True,
        separators=(",", ":"),
    )
    return enabled, ambiguities, hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _skill_directories(plugin_root: Path) -> list[tuple[str, Path]]:
    skills_root = plugin_root / "skills"
    if not skills_root.is_dir():
        return []
    try:
        return [
            (skill_file.parent.relative_to(skills_root).as_posix(), skill_file.parent)
            for skill_file in sorted(skills_root.rglob("SKILL.md"))
            if skill_file.is_file()
        ]
    except OSError as exc:
        raise CatalogError(f"cannot read skills from {plugin_root}: {exc}") from exc


def validate_local_subrat(plugin_root: Path) -> tuple[bool, str]:
    """Require clean local main; report origin divergence without blocking it."""

    def git(*arguments: str) -> str:
        return subprocess.run(
            ("git", *arguments), cwd=plugin_root, text=True, capture_output=True, check=True
        ).stdout.strip()

    try:
        if git("status", "--porcelain"):
            return False, "local Subrat checkout is dirty"
        if git("branch", "--show-current") != "main":
            return False, "local Subrat checkout is not on main"
        head = git("rev-parse", "HEAD")
    except (OSError, subprocess.CalledProcessError) as exc:
        return False, f"local Subrat validation failed: {exc}"

    try:
        remote = git("ls-remote", "--heads", "origin", "main")
    except (OSError, subprocess.CalledProcessError) as exc:
        return True, f"origin freshness unavailable; using clean local main: {exc}"
    if not remote or remote.split()[0] != head:
        return True, "local Subrat main differs from origin/main; using clean local main as requested"
    return True, ""


def _sources_for_plugin(plugin_id: str, root: Path) -> list[SkillSource]:
    plugin, marketplace = _plugin_parts(plugin_id)
    directories = _skill_directories(root)
    counts: dict[str, int] = {}
    for relative, _ in directories:
        basename = Path(relative).name
        counts[basename] = counts.get(basename, 0) + 1
    return [
        SkillSource(
            plugin_id=plugin_id,
            plugin=plugin,
            marketplace=marketplace,
            skill=relative.replace("/", ":") if counts[Path(relative).name] > 1 else Path(relative).name,
            relative_path=relative,
            path=path.resolve(),
            fingerprint=source_fingerprint(path),
        )
        for relative, path in directories
    ]


def discover_sources(
    home: Path,
    local_subrat_root: Path | None = None,
    local_validator: Callable[[Path], tuple[bool, str]] = validate_local_subrat,
    inventory_runner: InventoryRunner = _default_inventory_runner,
) -> Discovery:
    """Discover only explicitly enabled records from Claude's runtime inventory."""

    del home  # The authoritative inventory is the runtime command, never dotfiles.
    try:
        inventory, ambiguities, inventory_fingerprint = _runtime_inventory(inventory_runner)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, TypeError, ValueError) as exc:
        return Discovery(
            (), preserve_all_managed=True,
            warnings=(f"Claude plugin inventory unavailable; preserving all managed entries: {exc}",),
            inventory_fingerprint="inventory-unavailable",
        )

    sources: list[SkillSource] = []
    preserve: set[str] = set(ambiguities)
    warnings: list[str] = [
        f"ambiguous enabled plugin source for {plugin_id}: {', '.join(paths)}; preserving prior entries"
        for plugin_id, paths in sorted(ambiguities.items())
    ]
    for plugin_id, installed_root in inventory:
        root = installed_root
        plugin, _ = _plugin_parts(plugin_id)
        if plugin == "subrat" and local_subrat_root is not None:
            valid, reason = local_validator(local_subrat_root)
            if not valid:
                preserve.add(plugin_id)
                warnings.append(reason or "local Subrat validation failed")
                continue
            if reason:
                warnings.append(reason)
            root = local_subrat_root
        try:
            sources.extend(_sources_for_plugin(plugin_id, root))
        except (OSError, CatalogError) as exc:
            preserve.add(plugin_id)
            warnings.append(str(exc))
    return Discovery(
        skills=tuple(sources),
        preserve_plugin_ids=frozenset(preserve),
        preserve_all_managed=False,
        warnings=tuple(warnings),
        inventory_fingerprint=inventory_fingerprint,
        source_ambiguities=ambiguities,
    )


def _empty_manifest() -> dict[str, Any]:
    return {"version": MANIFEST_VERSION, "entries": {}, "claude_links": {}, "migrations": []}


def _manifest_is_v2(path: Path) -> bool:
    try:
        document = _json(path, {})
    except (OSError, json.JSONDecodeError):
        return False
    return isinstance(document, dict) and document.get("version") == MANIFEST_VERSION


def load_manifest(paths: CatalogPaths) -> dict[str, Any]:
    """Load only v2 ownership; legacy data is intentionally never trusted."""

    if not _manifest_is_v2(paths.manifest):
        return _empty_manifest()
    manifest = _json(paths.manifest, {})
    manifest.setdefault("entries", {})
    manifest.setdefault("claude_links", {})
    manifest.setdefault("migrations", [])
    return manifest


def _legacy_manifest_paths(paths: CatalogPaths) -> tuple[Path, ...]:
    candidates = list(paths.legacy_manifests())
    if (paths.manifest.exists() or paths.manifest.is_symlink()) and not _manifest_is_v2(paths.manifest):
        candidates.append(paths.manifest)
    return tuple(path for path in candidates if path.exists() or path.is_symlink())


def _name_sources(sources: Sequence[SkillSource]) -> tuple[dict[str, SkillSource], list[str]]:
    marketplaces: dict[str, set[str]] = {}
    for source in sources:
        marketplaces.setdefault(source.plugin, set()).add(source.marketplace)
    desired: dict[str, SkillSource] = {}
    collisions: set[str] = set()
    for source in sources:
        prefix = f"{source.marketplace}:{source.plugin}" if len(marketplaces[source.plugin]) > 1 else source.plugin
        name = f"{prefix}:{source.skill}"
        if name in desired:
            collisions.add(name)
        else:
            desired[name] = source
    for name in collisions:
        desired.pop(name, None)
    return desired, sorted(collisions)


def _is_direct_skill(path: Path) -> bool:
    return not path.is_symlink() and path.is_dir() and (path / "SKILL.md").is_file()


def _adoption_candidates(paths: CatalogPaths) -> tuple[dict[str, Path], list[str]]:
    candidates: dict[str, Path] = {}
    blocked: list[str] = []
    for host in ALL_HOSTS:
        root = paths.host_skills(host)
        if not root.is_dir() or root.is_symlink():
            continue
        try:
            children = sorted(root.iterdir())
        except OSError:
            continue
        for child in children:
            if not _is_direct_skill(child):
                continue
            central = paths.central / child.name
            if central.exists() or central.is_symlink():
                if _is_direct_skill(central) and _hash_file(central / "SKILL.md") == _hash_file(child / "SKILL.md"):
                    continue
                if host != "claude":
                    blocked.append(f"{host}:{child.name}")
                continue
            previous = candidates.get(child.name)
            if previous is None:
                candidates[child.name] = child
            elif _hash_file(previous / "SKILL.md") != _hash_file(child / "SKILL.md"):
                blocked.append(f"duplicate:{child.name}")
                candidates.pop(child.name, None)
    return candidates, blocked


def _directory_content_fingerprint(root: Path) -> str:
    content: dict[str, Any] = {}
    try:
        for child in sorted(root.rglob("*")):
            relative = child.relative_to(root).as_posix()
            if child.is_symlink():
                content[relative] = {"kind": "symlink", "target": os.readlink(child)}
            elif child.is_file():
                content[relative] = {"kind": "file", "hash": _hash_file(child)}
            elif child.is_dir():
                content[relative] = {"kind": "dir"}
    except OSError:
        return "unreadable"
    return hashlib.sha256(
        json.dumps(content, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _path_state(path: Path) -> dict[str, Any]:
    if path.is_symlink():
        return {"kind": "symlink", "target": os.readlink(path), "broken": not path.exists()}
    if not path.exists():
        return {"kind": "missing"}
    stat = path.stat()
    result: dict[str, Any] = {
        "kind": "dir" if path.is_dir() else "file",
        "mtime": stat.st_mtime_ns,
        "size": stat.st_size,
    }
    if path.is_file():
        try:
            result["hash"] = _hash_file(path)
        except OSError:
            result["hash"] = "unreadable"
    elif path.is_dir():
        result["tree_hash"] = _directory_content_fingerprint(path)
    return result


def state_fingerprint(
    paths: CatalogPaths,
    source_paths: Iterable[Path] = (),
    inventory_fingerprint: str = "",
) -> str:
    state: dict[str, Any] = {
        "inventory": inventory_fingerprint,
        "manifest": _path_state(paths.manifest),
        "legacy_manifests": {str(path): _path_state(path) for path in paths.legacy_manifests()},
        "central": {},
        "hosts": {},
        "sources": {},
    }
    if paths.central.is_dir() and not paths.central.is_symlink():
        state["central"] = {child.name: _path_state(child) for child in sorted(paths.central.iterdir())}
    else:
        state["central_root"] = _path_state(paths.central)
    for host in ALL_HOSTS:
        root = paths.host_skills(host)
        state["hosts"][host] = {"root": _path_state(root)}
        if root.is_dir() and not root.is_symlink():
            state["hosts"][host]["entries"] = {
                child.name: _path_state(child) for child in sorted(root.iterdir())
            }
    for path in sorted({Path(item) for item in source_paths}, key=str):
        state["sources"][str(path)] = _path_state(path)
    return hashlib.sha256(
        json.dumps(state, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _link_action(target: Path, source: Path) -> str:
    if target.is_symlink():
        current = (target.parent / os.readlink(target)).resolve(strict=False)
        if current == source.resolve(strict=False):
            return "unchanged" if target.exists() else "repair-broken-link"
        return "repair-broken-link" if not target.exists() else "update-source"
    return "blocked" if target.exists() else "add"


def plan_catalog(home: Path, discovery: Discovery) -> Plan:
    paths = CatalogPaths(home)
    trusted_v2 = _manifest_is_v2(paths.manifest)
    manifest = load_manifest(paths)
    previous: dict[str, Mapping[str, Any]] = manifest["entries"]
    previous_claude: dict[str, Mapping[str, Any]] = manifest["claude_links"]
    legacy_paths = _legacy_manifest_paths(paths)
    first_bootstrap = not trusted_v2
    named, collisions = _name_sources(discovery.skills)
    desired: dict[str, Mapping[str, Any]] = {}
    preserved: dict[str, Mapping[str, Any]] = {}
    deltas: list[Delta] = []

    if legacy_paths:
        for path in legacy_paths:
            deltas.append(Delta("update-source", "migration", path.name, str(path), "back up untrusted legacy manifest and replace with v2"))

    for plugin_id, ambiguous_paths in sorted(discovery.source_ambiguities.items()):
        deltas.append(Delta(
            "blocked",
            "central",
            plugin_id,
            detail=f"ambiguous enabled plugin install paths: {', '.join(ambiguous_paths)}",
        ))

    central_symlinks: list[Path] = []
    if first_bootstrap and paths.central.is_dir() and not paths.central.is_symlink():
        central_symlinks = [child for child in sorted(paths.central.iterdir()) if child.is_symlink()]
        for child in central_symlinks:
            deltas.append(Delta("remove-stale", "migration", child.name, os.readlink(child), "first-bootstrap central symlink cleanup with backup"))

    for name, source in named.items():
        desired[name] = {
            "kind": "plugin",
            "plugin_id": source.plugin_id,
            "source_path": str(source.path),
            "source_fingerprint": source.fingerprint,
            "relative_path": source.relative_path,
            "central_owned": True,
        }
        target = paths.central / name
        old = previous.get(name)
        if first_bootstrap and target.is_symlink():
            action, detail = "add", "recreate after backed-up bootstrap cleanup"
        elif (target.exists() or target.is_symlink()) and not (old and old.get("central_owned")):
            action, detail = "blocked", "unmanaged central entry"
        else:
            action, detail = _link_action(target, source.path), ""
            if action == "unchanged" and old and old.get("source_fingerprint") != source.fingerprint:
                action, detail = "update-source", "source content changed"
        deltas.append(Delta(action, "central", name, str(source.path), detail))

    for name in collisions:
        deltas.append(Delta("blocked", "central", name, detail="generated name collision"))

    for name, record in previous.items():
        if name in desired:
            continue
        if discovery.preserve_all_managed or record.get("plugin_id") in discovery.preserve_plugin_ids:
            preserved[name] = record
            deltas.append(Delta("unchanged", "central", name, record.get("source_path"), "source unavailable; preserved"))
        elif record.get("central_owned"):
            deltas.append(Delta("remove-stale", "central", name, detail="manifest-owned plugin skill no longer discovered"))

    adoptions, adoption_blocks = _adoption_candidates(paths)
    for name in sorted(set(adoptions) & set(desired)):
        adoption_blocks.append(f"catalog:{name}")
        adoptions.pop(name)
    for item in adoption_blocks:
        deltas.append(Delta("blocked", "migration", item, detail="host-only skill conflicts during adoption"))

    topology_wrong = any(
        _link_action(paths.host_skills(host), paths.central) != "unchanged"
        for host in WHOLE_DIRECTORY_HOSTS
    )
    bootstrap_required = first_bootstrap or topology_wrong or bool(adoptions) or bool(legacy_paths)

    standalone_names: set[str] = set(adoptions)
    if paths.central.is_dir() and not paths.central.is_symlink():
        standalone_names.update(child.name for child in paths.central.iterdir() if _is_direct_skill(child))
    for name in sorted(standalone_names):
        source = paths.central / name
        target = paths.host_skills("claude") / name
        old = previous_claude.get(name)
        if _is_direct_skill(target):
            action = "add" if name in adoptions else "blocked"
        elif (target.exists() or target.is_symlink()) and not (old and old.get("owned")):
            action = "blocked"
        else:
            action = _link_action(target, source)
        deltas.append(Delta(action, "claude", name, str(source)))
    for name, record in previous_claude.items():
        if name not in standalone_names and record.get("owned"):
            deltas.append(Delta("remove-stale", "claude", name, detail="owned standalone link no longer exists"))

    source_paths = [source.path for source in discovery.skills]
    fingerprint = state_fingerprint(paths, source_paths, discovery.inventory_fingerprint)
    warnings = list(discovery.warnings)
    if legacy_paths:
        warnings.append("legacy manifest ownership is untrusted; it will be backed up and replaced after successful bootstrap")
    return Plan(
        fingerprint=fingerprint,
        deltas=tuple(deltas),
        desired=desired,
        preserved=preserved,
        adoptions={
            name: {"source_path": str(path), "source_fingerprint": source_fingerprint(path)}
            for name, path in adoptions.items()
        },
        bootstrap_required=bootstrap_required,
        inventory_fingerprint=discovery.inventory_fingerprint,
        warnings=tuple(warnings),
    )


def _backup_id() -> str:
    return time.strftime("%Y%m%d-%H%M%S") + f"-{os.getpid()}"


def _copy_or_link(source: Path, destination: Path) -> None:
    if source.is_symlink():
        destination.symlink_to(os.readlink(source), target_is_directory=True)
    elif source.is_dir():
        shutil.copytree(source, destination, symlinks=True)
    else:
        shutil.copy2(source, destination, follow_symlinks=False)


def _write_json(path: Path, document: Mapping[str, Any]) -> None:
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _snapshot_bootstrap(paths: CatalogPaths, adoptions: Mapping[str, Mapping[str, str]], backup_id: str) -> Path:
    backup = paths.backup_root / backup_id
    if backup.exists():
        raise BootstrapError(f"backup already exists: {backup}")
    backup.mkdir(parents=True)
    (backup / "hosts").mkdir()
    (backup / "central-symlinks").mkdir()
    (backup / "manifests").mkdir()
    metadata: dict[str, Any] = {
        "id": backup_id,
        "hosts": {},
        "adoptions": {name: dict(value) for name, value in adoptions.items()},
        "central_initial_names": [],
        "central_symlinks": [],
        "manifests": [],
    }
    paths.central.mkdir(parents=True, exist_ok=True)
    metadata["central_initial_names"] = [child.name for child in sorted(paths.central.iterdir())]
    for host in ALL_HOSTS:
        root = paths.host_skills(host)
        metadata["hosts"][host] = _path_state(root)
        if root.exists() or root.is_symlink():
            _copy_or_link(root, backup / "hosts" / host)
    for child in sorted(paths.central.iterdir()):
        if child.is_symlink():
            metadata["central_symlinks"].append(child.name)
            _copy_or_link(child, backup / "central-symlinks" / child.name)
    manifest_candidates = [paths.manifest, *paths.legacy_manifests()]
    for index, manifest_path in enumerate(manifest_candidates):
        if manifest_path.exists() or manifest_path.is_symlink():
            snapshot_name = str(index)
            _copy_or_link(manifest_path, backup / "manifests" / snapshot_name)
            metadata["manifests"].append({"path": str(manifest_path), "snapshot": snapshot_name})
    _write_json(backup / "metadata.json", metadata)
    return backup


def _perform_bootstrap(paths: CatalogPaths, plan: Plan, backup_id: str | None = None) -> tuple[str, Path]:
    backup_id = backup_id or _backup_id()
    backup = _snapshot_bootstrap(paths, plan.adoptions, backup_id)
    try:
        # First-bootstrap exception: every preexisting central symlink was
        # inventoried and is now removed, while real dirs/files remain intact.
        metadata = _json(backup / "metadata.json", {})
        for name in metadata.get("central_symlinks", []):
            target = paths.central / name
            if target.is_symlink():
                target.unlink()
            elif target.exists():
                raise BootstrapError(f"central symlink changed before cleanup: {target}")
        for legacy in paths.legacy_manifests():
            if legacy.is_symlink() or legacy.is_file():
                legacy.unlink()
            elif legacy.exists():
                raise BootstrapError(f"legacy manifest path is not a file: {legacy}")
        if paths.manifest.exists() and not _manifest_is_v2(paths.manifest):
            if paths.manifest.is_symlink() or paths.manifest.is_file():
                paths.manifest.unlink()
            else:
                raise BootstrapError(f"manifest path is not a file: {paths.manifest}")
        for name, adoption in plan.adoptions.items():
            destination = paths.central / name
            if destination.exists() or destination.is_symlink():
                raise BootstrapError(f"adoption target appeared: {destination}")
            shutil.copytree(Path(adoption["source_path"]), destination, symlinks=True)
        for host in WHOLE_DIRECTORY_HOSTS:
            root = paths.host_skills(host)
            root.parent.mkdir(parents=True, exist_ok=True)
            if root.is_symlink() or root.is_file():
                root.unlink()
            elif root.exists():
                shutil.rmtree(root)
            root.symlink_to(paths.central, target_is_directory=True)
        claude = paths.host_skills("claude")
        claude.mkdir(parents=True, exist_ok=True)
        for name in plan.adoptions:
            target = claude / name
            if target.is_symlink() or target.is_file():
                target.unlink()
            elif target.exists():
                shutil.rmtree(target)
            target.symlink_to(paths.central / name, target_is_directory=True)
        return backup_id, backup
    except Exception as exc:
        try:
            _restore_snapshot(paths, backup)
        except Exception as rollback_exc:
            raise BootstrapError(f"bootstrap failed ({exc}); rollback also failed ({rollback_exc})") from exc
        raise BootstrapError(f"bootstrap failed and was rolled back: {exc}") from exc


def _restore_snapshot(paths: CatalogPaths, backup: Path) -> None:
    metadata = _json(backup / "metadata.json", None)
    if not isinstance(metadata, dict):
        raise BootstrapError("backup metadata is missing or invalid")
    # Remove only links introduced after the snapshot, then restore every
    # removed central symlink exactly. Real central entries are never replaced.
    initial_names = set(metadata.get("central_initial_names", []))
    if paths.central.is_dir() and not paths.central.is_symlink():
        for child in list(paths.central.iterdir()):
            if child.name not in initial_names and child.is_symlink():
                child.unlink()
    for name in metadata.get("adoptions", {}):
        adopted = paths.central / name
        if adopted.is_symlink() or adopted.is_file():
            adopted.unlink()
        elif adopted.exists():
            shutil.rmtree(adopted)
    for name in metadata.get("central_symlinks", []):
        target = paths.central / name
        if target.exists() or target.is_symlink():
            if not target.is_symlink():
                raise BootstrapError(f"refusing to overwrite newer real central entry: {target}")
            target.unlink()
        _copy_or_link(backup / "central-symlinks" / name, target)
    for host in ALL_HOSTS:
        root = paths.host_skills(host)
        if root.is_symlink() or root.is_file():
            root.unlink()
        elif root.exists():
            shutil.rmtree(root)
        snapshot = backup / "hosts" / host
        if snapshot.exists() or snapshot.is_symlink():
            root.parent.mkdir(parents=True, exist_ok=True)
            _copy_or_link(snapshot, root)
    manifest_paths = {Path(item["path"]): item["snapshot"] for item in metadata.get("manifests", [])}
    for path in (paths.manifest, *paths.legacy_manifests()):
        if path.is_symlink() or path.is_file():
            path.unlink()
        elif path.exists():
            raise BootstrapError(f"refusing to overwrite manifest directory: {path}")
        if path in manifest_paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            _copy_or_link(backup / "manifests" / manifest_paths[path], path)


def _atomic_manifest(path: Path, manifest: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    _write_json(temporary, manifest)
    os.replace(temporary, path)


def _replace_link(target: Path, source: Path) -> None:
    temporary = target.with_name(target.name + f".tmp-{os.getpid()}")
    if temporary.is_symlink() or temporary.exists():
        temporary.unlink() if not temporary.is_dir() or temporary.is_symlink() else shutil.rmtree(temporary)
    temporary.symlink_to(source, target_is_directory=True)
    if target.is_symlink() or target.is_file():
        target.unlink()
    os.replace(temporary, target)


def apply_plan(home: Path, plan: Plan, approved_plan_id: str | None = None) -> ApplyResult:
    if approved_plan_id is not None and approved_plan_id != plan.fingerprint:
        raise StateChangedError("approved plan id does not match the current plan")
    paths = CatalogPaths(home)
    source_paths = [Path(record["source_path"]) for record in plan.desired.values()]
    if state_fingerprint(paths, source_paths, plan.inventory_fingerprint) != plan.fingerprint:
        raise StateChangedError("catalog state changed after planning; generate a new plan")

    backup_id: str | None = None
    backup: Path | None = None
    if plan.bootstrap_required:
        backup_id, backup = _perform_bootstrap(paths, plan)

    manifest = load_manifest(paths)
    entries: dict[str, Any] = dict(manifest["entries"])
    claude_links: dict[str, Any] = dict(manifest["claude_links"])
    applied: list[Delta] = []
    failed: list[tuple[Delta, str]] = []
    try:
        for delta in plan.deltas:
            if delta.action in ("unchanged", "blocked") or delta.target == "migration":
                continue
            try:
                if delta.target == "central":
                    target = paths.central / delta.name
                    if delta.action in ("add", "update-source", "repair-broken-link"):
                        if target.exists() and not target.is_symlink():
                            raise CatalogError("refusing to replace unmanaged central entry")
                        _replace_link(target, Path(delta.source or ""))
                        entries[delta.name] = dict(plan.desired[delta.name])
                    elif delta.action == "remove-stale":
                        record = entries.get(delta.name)
                        if not record or not record.get("central_owned"):
                            raise CatalogError("refusing to remove an unowned central entry")
                        if target.is_symlink():
                            target.unlink()
                        elif target.exists():
                            raise CatalogError("owned link was replaced by an unmanaged real entry")
                        entries.pop(delta.name, None)
                elif delta.target == "claude":
                    target = paths.host_skills("claude") / delta.name
                    if delta.action == "remove-stale":
                        record = claude_links.get(delta.name)
                        if not record or not record.get("owned"):
                            raise CatalogError("refusing to remove an unowned Claude entry")
                        if target.is_symlink():
                            target.unlink()
                        elif target.exists():
                            raise CatalogError("owned Claude link was replaced by an unmanaged real entry")
                        claude_links.pop(delta.name, None)
                    else:
                        if target.exists() and not target.is_symlink():
                            raise CatalogError("refusing to replace unmanaged Claude entry")
                        target.parent.mkdir(parents=True, exist_ok=True)
                        _replace_link(target, Path(delta.source or ""))
                        claude_links[delta.name] = {"source_path": delta.source, "owned": True}
                applied.append(delta)
            except Exception as exc:
                failed.append((delta, str(exc)))

        if backup is not None and failed:
            raise BootstrapError(f"bootstrap reconcile failed: {failed[0][1]}")
        entries.update({name: dict(record) for name, record in plan.preserved.items()})
        for name, record in plan.desired.items():
            delta = next((item for item in plan.deltas if item.target == "central" and item.name == name), None)
            if delta and delta.action == "unchanged" and name in entries:
                entries[name] = dict(record)
        migrations = list(manifest.get("migrations", []))
        if backup_id:
            migrations.append({"backup_id": backup_id, "adoptions": dict(plan.adoptions)})
        new_manifest = {
            "version": MANIFEST_VERSION,
            "entries": entries,
            "claude_links": claude_links,
            "migrations": migrations,
        }
        _atomic_manifest(paths.manifest, new_manifest)
        if backup is not None:
            metadata = _json(backup / "metadata.json", {})
            metadata["rollback_guard_fingerprint"] = state_fingerprint(paths)
            _write_json(backup / "metadata.json", metadata)
        return ApplyResult(tuple(applied), tuple(failed), backup_id)
    except Exception as exc:
        if backup is not None:
            try:
                _restore_snapshot(paths, backup)
            except Exception as rollback_exc:
                raise BootstrapError(f"bootstrap apply failed ({exc}); rollback also failed ({rollback_exc})") from exc
            raise BootstrapError(f"bootstrap apply failed and was rolled back: {exc}") from exc
        raise


def _tree_fingerprint(root: Path) -> str:
    state: dict[str, Any] = {}
    for path in sorted(root.rglob("*")):
        state[str(path.relative_to(root))] = _path_state(path)
    return hashlib.sha256(json.dumps(state, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def plan_rollback(home: Path, backup_id: str) -> RollbackPlan:
    paths = CatalogPaths(home)
    backup = paths.backup_root / backup_id
    if not backup.is_dir():
        raise BootstrapError(f"backup not found: {backup_id}")
    metadata = _json(backup / "metadata.json", {})
    guard = metadata.get("rollback_guard_fingerprint")
    current = state_fingerprint(paths)
    if not isinstance(guard, str) or current != guard:
        raise StateChangedError("current topology or adopted content differs from the completed bootstrap")
    fingerprint = hashlib.sha256(f"{current}\0{_tree_fingerprint(backup)}".encode()).hexdigest()
    summary = {
        "hosts": sorted(metadata.get("hosts", {})),
        "central_symlinks": list(metadata.get("central_symlinks", [])),
        "adoptions": sorted(metadata.get("adoptions", {})),
        "manifest_snapshots": len(metadata.get("manifests", [])),
    }
    return RollbackPlan(backup_id, fingerprint, summary)


def rollback(home: Path, backup_id: str, approved_plan_id: str) -> None:
    plan = plan_rollback(home, backup_id)
    if approved_plan_id != plan.fingerprint:
        raise StateChangedError("approved rollback plan id does not match current rollback state")
    _restore_snapshot(CatalogPaths(home), CatalogPaths(home).backup_root / backup_id)
    # Backups intentionally remain available after rollback.


def _print(document: Mapping[str, Any]) -> None:
    print(json.dumps(document, indent=2, sort_keys=True))


def main(argv: Sequence[str] | None = None, inventory_runner: InventoryRunner = _default_inventory_runner) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home())
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("plan", "apply"):
        child = commands.add_parser(command)
        child.add_argument("plugin_root", type=Path)
        if command == "apply":
            child.add_argument("--plan-id", required=True)
            child.add_argument("--approved", action="store_true")
    rollback_plan_parser = commands.add_parser("rollback-plan")
    rollback_plan_parser.add_argument("backup_id")
    rollback_parser = commands.add_parser("rollback")
    rollback_parser.add_argument("backup_id")
    rollback_parser.add_argument("--plan-id", required=True)
    rollback_parser.add_argument("--approved", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.command == "rollback-plan":
            _print(plan_rollback(args.home, args.backup_id).to_dict())
            return 0
        if args.command == "rollback":
            if not args.approved:
                raise CatalogError("rollback requires --approved")
            rollback(args.home, args.backup_id, args.plan_id)
            return 0
        discovery = discover_sources(args.home, args.plugin_root, inventory_runner=inventory_runner)
        plan = plan_catalog(args.home, discovery)
        if args.command == "plan":
            _print(plan.to_dict())
            return 0
        if not args.approved:
            raise CatalogError("apply requires --approved")
        if args.plan_id != plan.fingerprint:
            raise StateChangedError("--plan-id does not match the current plan fingerprint")
        result = apply_plan(args.home, plan, args.plan_id)
        _print({
            "backup_id": result.backup_id,
            "applied": [dataclasses.asdict(item) for item in result.applied],
            "failed": [{"delta": dataclasses.asdict(item), "error": error} for item, error in result.failed],
        })
        return 1 if result.failed else 0
    except CatalogError as exc:
        print(f"skill catalog: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
