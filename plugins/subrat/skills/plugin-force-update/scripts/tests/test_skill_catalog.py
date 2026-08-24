from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

import skill_catalog as catalog  # noqa: E402


class SkillCatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.home_environment = mock.patch.dict(os.environ, {"HOME": str(self.home)})
        self.home_environment.start()
        self.addCleanup(self.home_environment.stop)
        self.paths = catalog.CatalogPaths(self.home)

    def skill(self, root: Path, relative: str, body: str = "skill") -> Path:
        directory = root / "skills" / relative
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "SKILL.md").write_text(body, encoding="utf-8")
        return directory

    def standalone(self, root: Path, name: str, body: str = "standalone") -> Path:
        directory = root / name
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "SKILL.md").write_text(body, encoding="utf-8")
        return directory

    def inventory_runner(self, records: list[dict]) -> catalog.InventoryRunner:
        payload = json.dumps(records)

        def run(command: catalog.Sequence[str]) -> str:
            self.assertEqual(tuple(command), ("claude", "plugin", "list", "--json"))
            return payload

        return run

    def discovery_for(self, records: list[dict], local_root: Path | None = None,
                      validator=None) -> catalog.Discovery:
        arguments = {}
        if validator is not None:
            arguments["local_validator"] = validator
        return catalog.discover_sources(
            self.home,
            local_root,
            inventory_runner=self.inventory_runner(records),
            **arguments,
        )

    def shared_topology(self) -> None:
        self.paths.central.mkdir(parents=True, exist_ok=True)
        self.paths.host_skills("claude").mkdir(parents=True, exist_ok=True)
        for host in catalog.WHOLE_DIRECTORY_HOSTS:
            root = self.paths.host_skills(host)
            root.parent.mkdir(parents=True, exist_ok=True)
            root.symlink_to(self.paths.central, target_is_directory=True)

    def write_v2(self, entries: dict | None = None, claude_links: dict | None = None) -> None:
        self.paths.manifest.parent.mkdir(parents=True, exist_ok=True)
        self.paths.manifest.write_text(json.dumps({
            "version": 2,
            "entries": entries or {},
            "claude_links": claude_links or {},
            "migrations": [],
        }), encoding="utf-8")

    def source(self, plugin_id: str, root: Path, relative: str = "alpha") -> catalog.SkillSource:
        path = self.skill(root, relative)
        plugin, marketplace = catalog._plugin_parts(plugin_id)
        return catalog.SkillSource(
            plugin_id, plugin, marketplace, Path(relative).name, relative,
            path.resolve(), catalog.source_fingerprint(path),
        )

    def test_runtime_claude_inventory_uses_only_explicitly_enabled_records(self) -> None:
        enabled = self.home / "plugins" / "enabled"
        disabled = self.home / "plugins" / "disabled"
        implicit = self.home / "plugins" / "implicit"
        self.skill(enabled, "one")
        self.skill(disabled, "two")
        self.skill(implicit, "three")
        runner = self.inventory_runner([
            {"id": "enabled@market", "installPath": str(enabled), "enabled": True},
            {"id": "disabled@market", "installPath": str(disabled), "enabled": False},
            {"id": "implicit@market", "installPath": str(implicit)},
            {"id": "missing-path@market", "enabled": True},
        ])

        result = catalog.discover_sources(self.home, inventory_runner=runner)

        self.assertEqual([item.plugin_id for item in result.skills], ["enabled@market"])
        self.assertFalse(result.preserve_all_managed)
        self.assertTrue(result.inventory_fingerprint)

    def test_exact_duplicate_enabled_inventory_records_are_deduplicated(self) -> None:
        root = self.home / "plugin"
        self.skill(root, "alpha")
        duplicate_runner = self.inventory_runner([
            {"id": "plug@market", "installPath": str(root), "enabled": True, "scope": "user"},
            {"id": "plug@market", "installPath": str(root / "."), "enabled": True, "scope": "project"},
        ])
        single_runner = self.inventory_runner([
            {"id": "plug@market", "installPath": str(root), "enabled": True},
        ])

        duplicate = catalog.discover_sources(self.home, inventory_runner=duplicate_runner)
        single = catalog.discover_sources(self.home, inventory_runner=single_runner)

        self.assertEqual(len(duplicate.skills), 1)
        self.assertEqual(duplicate.skills[0].plugin_id, "plug@market")
        self.assertFalse(duplicate.source_ambiguities)
        self.assertEqual(duplicate.inventory_fingerprint, single.inventory_fingerprint)

    def test_divergent_duplicate_enabled_inventory_is_ambiguous_and_preserved(self) -> None:
        first = self.home / "plugin-user"
        second = self.home / "plugin-project"
        self.skill(first, "alpha", "user")
        self.skill(second, "alpha", "project")
        self.shared_topology()
        old_source = self.skill(self.home / "old", "alpha", "old")
        old_link = self.paths.central / "plug:alpha"
        old_link.symlink_to(old_source, target_is_directory=True)
        old_record = {
            "plugin_id": "plug@market", "source_path": str(old_source),
            "source_fingerprint": "old", "central_owned": True,
        }
        self.write_v2({"plug:alpha": old_record})
        runner = self.inventory_runner([
            {"id": "plug@market", "installPath": str(first), "enabled": True, "scope": "user"},
            {"id": "plug@market", "installPath": str(second), "enabled": True, "scope": "project"},
        ])

        discovery = catalog.discover_sources(self.home, inventory_runner=runner)
        plan = catalog.plan_catalog(self.home, discovery)

        self.assertFalse(discovery.skills)
        self.assertEqual(discovery.preserve_plugin_ids, {"plug@market"})
        self.assertEqual(set(discovery.source_ambiguities["plug@market"]), {str(first.resolve()), str(second.resolve())})
        self.assertTrue(any("ambiguous enabled plugin source" in warning for warning in discovery.warnings))
        self.assertEqual(plan.preserved["plug:alpha"], old_record)
        self.assertTrue(any(
            delta.action == "blocked" and delta.name == "plug@market" and "ambiguous" in delta.detail
            for delta in plan.deltas
        ))
        self.assertFalse(any(delta.detail == "generated name collision" for delta in plan.deltas))

    def test_runtime_inventory_supports_plugins_object(self) -> None:
        root = self.home / "plugin"
        self.skill(root, "one")
        runner = lambda _: json.dumps({"plugins": {
            "plug@market": {"installPath": str(root), "enabled": True},
            "off@market": {"installPath": str(root), "enabled": False},
        }})

        result = catalog.discover_sources(self.home, inventory_runner=runner)

        self.assertEqual([item.plugin_id for item in result.skills], ["plug@market"])

    def test_inventory_command_failure_preserves_all_previous_managed_entries(self) -> None:
        self.shared_topology()
        old_source = self.skill(self.home / "old-plugin", "old")
        managed = self.paths.central / "old:old"
        managed.symlink_to(old_source, target_is_directory=True)
        record = {
            "plugin_id": "old@market", "source_path": str(old_source),
            "source_fingerprint": "old", "central_owned": True,
        }
        self.write_v2({"old:old": record})

        def fail(_: catalog.Sequence[str]) -> str:
            raise OSError("claude unavailable")

        discovery = catalog.discover_sources(self.home, inventory_runner=fail)
        plan = catalog.plan_catalog(self.home, discovery)

        self.assertTrue(discovery.preserve_all_managed)
        self.assertEqual(plan.preserved["old:old"], record)
        self.assertEqual(
            next(delta.action for delta in plan.deltas if delta.name == "old:old"),
            "unchanged",
        )
        self.assertFalse(any(delta.action == "remove-stale" and delta.target == "central" for delta in plan.deltas))

    def test_invalid_inventory_json_also_preserves_all(self) -> None:
        result = catalog.discover_sources(self.home, inventory_runner=lambda _: "not json")
        self.assertTrue(result.preserve_all_managed)
        self.assertIn("preserving all", result.warnings[0])

    def test_individual_plugin_source_read_failure_preserves_only_that_plugin(self) -> None:
        root = self.home / "bad-plugin"
        root.mkdir()
        runner = self.inventory_runner([
            {"id": "bad@market", "installPath": str(root), "enabled": True},
        ])
        with mock.patch.object(catalog, "_sources_for_plugin", side_effect=catalog.CatalogError("read failed")):
            result = catalog.discover_sources(self.home, inventory_runner=runner)
        self.assertFalse(result.preserve_all_managed)
        self.assertEqual(result.preserve_plugin_ids, {"bad@market"})

    def test_valid_local_subrat_overrides_runtime_install_path(self) -> None:
        cached = self.home / "cache" / "subrat"
        local = self.home / "checkout" / "plugins" / "subrat"
        self.skill(cached, "cached")
        local_skill = self.skill(local, "local")

        result = self.discovery_for(
            [{"id": "subrat@subrat-ai", "installPath": str(cached), "enabled": True}],
            local,
            lambda _: (True, ""),
        )

        self.assertEqual([item.path for item in result.skills], [local_skill.resolve()])

    def test_clean_local_subrat_with_origin_divergence_is_used_with_warning(self) -> None:
        cached = self.home / "cache" / "subrat"
        local = self.home / "checkout" / "plugins" / "subrat"
        self.skill(cached, "cached")
        local_skill = self.skill(local, "local")

        result = self.discovery_for(
            [{"id": "subrat@subrat-ai", "installPath": str(cached), "enabled": True}],
            local,
            lambda _: (True, "local main differs from origin; using local main"),
        )

        self.assertEqual([item.path for item in result.skills], [local_skill.resolve()])
        self.assertIn("local main differs from origin; using local main", result.warnings)

    def test_failed_local_subrat_validation_preserves_subrat(self) -> None:
        cached = self.home / "cache" / "subrat"
        self.skill(cached, "cached")
        result = self.discovery_for(
            [{"id": "subrat@subrat-ai", "installPath": str(cached), "enabled": True}],
            self.home / "local",
            lambda _: (False, "origin failed"),
        )
        self.assertEqual(result.preserve_plugin_ids, {"subrat@subrat-ai"})
        self.assertIn("origin failed", result.warnings)

    def test_manifest_is_outside_central_skills(self) -> None:
        self.assertEqual(self.paths.manifest, self.home / ".agents" / "subrat-skill-catalog.json")
        self.assertNotEqual(self.paths.manifest.parent, self.paths.central)

    def test_v1_manifest_is_untrusted_planned_backed_up_and_replaced(self) -> None:
        self.shared_topology()
        self.paths.manifest.write_text(json.dumps({
            "version": 1,
            "entries": {"claimed": {"central_owned": True, "plugin_id": "old@market"}},
        }), encoding="utf-8")
        real = self.standalone(self.paths.central, "claimed", "real user skill")
        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))

        self.assertTrue(plan.bootstrap_required)
        self.assertTrue(any(delta.target == "migration" and delta.name == catalog.MANIFEST_NAME for delta in plan.deltas))
        self.assertTrue(any("untrusted" in warning for warning in plan.warnings))
        result = catalog.apply_plan(self.home, plan, plan.fingerprint)

        self.assertTrue(real.is_dir())
        self.assertEqual(catalog.load_manifest(self.paths)["version"], 2)
        backup_manifest = self.paths.backup_root / (result.backup_id or "") / "manifests" / "0"
        self.assertEqual(json.loads(backup_manifest.read_text())["version"], 1)

    def test_legacy_central_manifest_is_migrated_without_trusting_ownership(self) -> None:
        self.shared_topology()
        legacy = self.paths.central / catalog.LEGACY_MANIFEST_NAMES[0]
        legacy.write_text(json.dumps({"version": 1, "entries": {"anything": {"central_owned": True}}}), encoding="utf-8")

        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))
        result = catalog.apply_plan(self.home, plan, plan.fingerprint)

        self.assertFalse(legacy.exists())
        self.assertTrue(self.paths.manifest.is_file())
        metadata = json.loads((self.paths.backup_root / (result.backup_id or "") / "metadata.json").read_text())
        self.assertTrue(any(item["path"] == str(legacy) for item in metadata["manifests"]))

    def test_first_bootstrap_removes_all_central_symlinks_but_preserves_real_entries(self) -> None:
        self.shared_topology()
        external = self.standalone(self.home / "external", "linked")
        legacy_link = self.paths.central / "legacy-link"
        legacy_link.symlink_to(external, target_is_directory=True)
        real_skill = self.standalone(self.paths.central, "real-skill")
        note = self.paths.central / "README.txt"
        note.write_text("keep", encoding="utf-8")

        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))
        self.assertTrue(any(
            delta.target == "migration" and delta.action == "remove-stale" and delta.name == "legacy-link"
            for delta in plan.deltas
        ))
        catalog.apply_plan(self.home, plan, plan.fingerprint)

        self.assertFalse(legacy_link.is_symlink())
        self.assertTrue(real_skill.is_dir())
        self.assertEqual(note.read_text(), "keep")

    def test_bootstrap_failure_restores_hosts_central_symlinks_and_manifest(self) -> None:
        for host in catalog.ALL_HOSTS:
            self.standalone(self.paths.host_skills(host), "legacy", host)
        external = self.standalone(self.home / "external", "skill")
        central_link = self.paths.central / "legacy-link"
        self.paths.central.mkdir(parents=True, exist_ok=True)
        central_link.symlink_to(external, target_is_directory=True)
        old_manifest = {"version": 1, "old": True}
        self.paths.manifest.write_text(json.dumps(old_manifest), encoding="utf-8")
        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))
        original = Path.symlink_to

        def fail_cursor(path: Path, target: Path, target_is_directory: bool = False) -> None:
            if path == self.paths.host_skills("cursor"):
                raise OSError("injected failure")
            original(path, target, target_is_directory=target_is_directory)

        with mock.patch.object(Path, "symlink_to", autospec=True, side_effect=fail_cursor):
            with self.assertRaises(catalog.BootstrapError):
                catalog._perform_bootstrap(self.paths, plan, "failure")

        for host in catalog.ALL_HOSTS:
            self.assertFalse(self.paths.host_skills(host).is_symlink())
            self.assertEqual((self.paths.host_skills(host) / "legacy" / "SKILL.md").read_text(), host)
        self.assertTrue(central_link.is_symlink())
        self.assertEqual(json.loads(self.paths.manifest.read_text()), old_manifest)
        self.assertTrue((self.paths.backup_root / "failure").is_dir())

    def test_bootstrap_cleanup_recreates_desired_managed_link(self) -> None:
        self.shared_topology()
        source = self.source("plug@market", self.home / "plugin")
        old = self.paths.central / "plug:alpha"
        old.symlink_to(self.home / "obsolete", target_is_directory=True)
        discovery = catalog.Discovery((source,), inventory_fingerprint="inventory")

        plan = catalog.plan_catalog(self.home, discovery)
        delta = next(item for item in plan.deltas if item.target == "central")
        self.assertEqual(delta.action, "add")
        catalog.apply_plan(self.home, plan, plan.fingerprint)

        self.assertEqual(old.resolve(), source.path.resolve())
        self.assertTrue(catalog.load_manifest(self.paths)["entries"]["plug:alpha"]["central_owned"])

    def test_rollback_restores_removed_central_symlink_and_old_manifest_exactly(self) -> None:
        self.shared_topology()
        relative_target = Path("../../external/skill")
        external = self.home / "external" / "skill"
        external.mkdir(parents=True)
        link = self.paths.central / "legacy"
        link.symlink_to(relative_target, target_is_directory=True)
        old_manifest = {"version": 1, "custom": "preserve me"}
        self.paths.manifest.write_text(json.dumps(old_manifest), encoding="utf-8")
        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))
        result = catalog.apply_plan(self.home, plan, plan.fingerprint)
        backup_id = result.backup_id or ""

        rollback_plan = catalog.plan_rollback(self.home, backup_id)
        catalog.rollback(self.home, backup_id, rollback_plan.fingerprint)

        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), str(relative_target))
        self.assertEqual(json.loads(self.paths.manifest.read_text()), old_manifest)
        self.assertTrue((self.paths.backup_root / backup_id).is_dir())

    def test_rollback_removes_new_manifest_when_none_existed(self) -> None:
        self.shared_topology()
        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))
        result = catalog.apply_plan(self.home, plan, plan.fingerprint)
        rollback_plan = catalog.plan_rollback(self.home, result.backup_id or "")

        catalog.rollback(self.home, result.backup_id or "", rollback_plan.fingerprint)

        self.assertFalse(self.paths.manifest.exists())
        self.assertTrue((self.paths.backup_root / (result.backup_id or "")).exists())

    def test_rollback_plan_refuses_changed_topology_or_content(self) -> None:
        for host in catalog.ALL_HOSTS:
            self.paths.host_skills(host).mkdir(parents=True, exist_ok=True)
        adopted_source = self.standalone(self.paths.host_skills("codex"), "host-only", "original")
        references = adopted_source / "references"
        references.mkdir()
        (references / "details.md").write_text("original reference", encoding="utf-8")
        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))
        result = catalog.apply_plan(self.home, plan, plan.fingerprint)
        (self.paths.central / "host-only" / "references" / "details.md").write_text("newer reference", encoding="utf-8")

        with self.assertRaises(catalog.StateChangedError):
            catalog.plan_rollback(self.home, result.backup_id or "")
        self.assertEqual(adopted_source.name, "host-only")

    def test_rollback_rechecks_fingerprint_after_preview(self) -> None:
        self.shared_topology()
        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))
        result = catalog.apply_plan(self.home, plan, plan.fingerprint)
        preview = catalog.plan_rollback(self.home, result.backup_id or "")
        marker = self.paths.central / "newer.txt"
        marker.write_text("changed", encoding="utf-8")

        with self.assertRaises(catalog.StateChangedError):
            catalog.rollback(self.home, result.backup_id or "", preview.fingerprint)
        self.assertTrue(marker.exists())

    def test_apply_cli_requires_exact_approved_plan_fingerprint(self) -> None:
        self.shared_topology()
        self.write_v2()
        plugin = self.home / "plugin"
        self.skill(plugin, "alpha")
        records = [{"id": "plug@market", "installPath": str(plugin), "enabled": True}]
        runner = self.inventory_runner(records)
        discovery = catalog.discover_sources(self.home, inventory_runner=runner)
        plan = catalog.plan_catalog(self.home, discovery)

        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            status = catalog.main([
                "--home", str(self.home), "apply", str(self.home / "unused-local"),
                "--plan-id", plan.fingerprint, "--approved",
            ], inventory_runner=runner)

        self.assertEqual(status, 0, output.getvalue())
        self.assertTrue((self.paths.central / "plug:alpha").is_symlink())

    def test_apply_cli_rejects_stale_or_wrong_plan_fingerprint(self) -> None:
        self.shared_topology()
        self.write_v2()
        plugin = self.home / "plugin"
        self.skill(plugin, "alpha")
        runner = self.inventory_runner([
            {"id": "plug@market", "installPath": str(plugin), "enabled": True},
        ])
        output = io.StringIO()

        with redirect_stdout(output), redirect_stderr(output):
            status = catalog.main([
                "--home", str(self.home), "apply", str(self.home / "unused-local"),
                "--plan-id", "stale", "--approved",
            ], inventory_runner=runner)

        self.assertEqual(status, 2)
        self.assertIn("does not match", output.getvalue())
        self.assertFalse((self.paths.central / "plug:alpha").exists())

    def test_rollback_cli_requires_exact_plan_id_and_approval(self) -> None:
        self.shared_topology()
        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))
        result = catalog.apply_plan(self.home, plan, plan.fingerprint)
        preview = catalog.plan_rollback(self.home, result.backup_id or "")
        output = io.StringIO()

        with redirect_stdout(output), redirect_stderr(output):
            bad = catalog.main([
                "--home", str(self.home), "rollback", result.backup_id or "",
                "--plan-id", "wrong", "--approved",
            ])
        self.assertEqual(bad, 2)
        self.assertTrue(self.paths.manifest.exists())

        with redirect_stdout(output), redirect_stderr(output):
            good = catalog.main([
                "--home", str(self.home), "rollback", result.backup_id or "",
                "--plan-id", preview.fingerprint, "--approved",
            ])
        self.assertEqual(good, 0, output.getvalue())
        self.assertFalse(self.paths.manifest.exists())

    def test_naming_marketplace_collision_and_nested_duplicate(self) -> None:
        first_root = self.home / "first"
        second_root = self.home / "second"
        self.skill(first_root, "a/deploy")
        self.skill(first_root, "b/deploy")
        self.skill(second_root, "deploy")
        first = catalog._sources_for_plugin("same@one", first_root)
        second = catalog._sources_for_plugin("same@two", second_root)
        self.shared_topology()
        self.write_v2()

        plan = catalog.plan_catalog(self.home, catalog.Discovery(tuple(first + second), inventory_fingerprint="inventory"))

        self.assertEqual(set(plan.desired), {
            "one:same:a:deploy", "one:same:b:deploy", "two:same:deploy",
        })

    def test_differing_claude_real_skill_defers_to_normal_conflict_but_replaceable_host_blocks_migration(self) -> None:
        self.shared_topology()
        self.write_v2()
        self.standalone(self.paths.central, "personal", "central")
        self.standalone(self.paths.host_skills("claude"), "personal", "claude differs")

        claude_plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))

        self.assertFalse(any(
            delta.target == "migration" and delta.name == "claude:personal"
            for delta in claude_plan.deltas
        ))
        self.assertTrue(any(
            delta.target == "claude" and delta.name == "personal" and delta.action == "blocked"
            for delta in claude_plan.deltas
        ))

        codex = self.paths.host_skills("codex")
        codex.unlink()
        self.standalone(codex, "personal", "codex differs")
        replaceable_plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))

        self.assertTrue(any(
            delta.target == "migration" and delta.name == "codex:personal" and delta.action == "blocked"
            for delta in replaceable_plan.deltas
        ))

    def test_claude_gets_standalone_links_but_not_plugin_links(self) -> None:
        self.shared_topology()
        self.write_v2()
        standalone = self.standalone(self.paths.central, "personal")
        source = self.source("plug@market", self.home / "plugin")
        discovery = catalog.Discovery((source,), inventory_fingerprint="inventory")
        plan = catalog.plan_catalog(self.home, discovery)
        catalog.apply_plan(self.home, plan, plan.fingerprint)

        claude = self.paths.host_skills("claude")
        self.assertTrue((claude / "personal").is_symlink())
        self.assertEqual((claude / "personal").resolve(), standalone.resolve())
        self.assertFalse((claude / "plug:alpha").exists())

    def test_stale_removal_requires_manifest_ownership(self) -> None:
        self.shared_topology()
        old_source = self.skill(self.home / "old", "skill")
        owned = self.paths.central / "old:skill"
        owned.symlink_to(old_source, target_is_directory=True)
        unmanaged = self.paths.central / "unmanaged-link"
        unmanaged.symlink_to(old_source, target_is_directory=True)
        self.write_v2({"old:skill": {
            "plugin_id": "old@market", "source_path": str(old_source),
            "source_fingerprint": "old", "central_owned": True,
        }})

        plan = catalog.plan_catalog(self.home, catalog.Discovery((), inventory_fingerprint="inventory"))
        catalog.apply_plan(self.home, plan, plan.fingerprint)

        self.assertFalse(owned.is_symlink())
        self.assertTrue(unmanaged.is_symlink())

    def test_routine_reconcile_is_idempotent_and_records_v2_ownership(self) -> None:
        self.shared_topology()
        self.write_v2()
        source = self.source("plug@market", self.home / "plugin")
        discovery = catalog.Discovery((source,), inventory_fingerprint="inventory")
        first = catalog.plan_catalog(self.home, discovery)
        catalog.apply_plan(self.home, first, first.fingerprint)

        second = catalog.plan_catalog(self.home, discovery)
        central = [delta for delta in second.deltas if delta.target == "central"]
        record = catalog.load_manifest(self.paths)["entries"]["plug:alpha"]

        self.assertEqual([(item.name, item.action) for item in central], [("plug:alpha", "unchanged")])
        self.assertEqual(record["plugin_id"], "plug@market")
        self.assertEqual(record["source_path"], str(source.path))
        self.assertEqual(record["source_fingerprint"], source.fingerprint)
        self.assertTrue(record["central_owned"])

    def test_unmanaged_real_central_and_claude_entries_are_never_replaced(self) -> None:
        self.shared_topology()
        self.write_v2()
        central_real = self.standalone(self.paths.central, "plug:alpha", "central")
        claude_real = self.standalone(self.paths.host_skills("claude"), "personal", "claude")
        self.standalone(self.paths.central, "personal", "central-personal")
        source = self.source("plug@market", self.home / "plugin")

        plan = catalog.plan_catalog(self.home, catalog.Discovery((source,), inventory_fingerprint="inventory"))
        blocked = {(item.target, item.name) for item in plan.deltas if item.action == "blocked"}
        catalog.apply_plan(self.home, plan, plan.fingerprint)

        self.assertIn(("central", "plug:alpha"), blocked)
        self.assertIn(("claude", "personal"), blocked)
        self.assertEqual((central_real / "SKILL.md").read_text(), "central")
        self.assertEqual((claude_real / "SKILL.md").read_text(), "claude")

    def test_plan_fingerprint_includes_inventory_and_source_state(self) -> None:
        self.shared_topology()
        self.write_v2()
        source = self.source("plug@market", self.home / "plugin")
        first = catalog.plan_catalog(self.home, catalog.Discovery((source,), inventory_fingerprint="inventory-a"))
        second = catalog.plan_catalog(self.home, catalog.Discovery((source,), inventory_fingerprint="inventory-b"))
        self.assertNotEqual(first.fingerprint, second.fingerprint)

        (source.path / "SKILL.md").write_text("changed", encoding="utf-8")
        with self.assertRaises(catalog.StateChangedError):
            catalog.apply_plan(self.home, first, first.fingerprint)


if __name__ == "__main__":
    unittest.main()
