import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "SKILL.md"
REFERENCES = [ROOT / "references" / name for name in ("digest.md", "inspect.md", "wireframe.md")]
THEME = ROOT / "assets" / "theme.css"

RULE = re.compile(r"(?m)^([^@{}\n][^{\n]*)\{([^}]*)\}")


def stylesheet(source=None):
    """Top-level rules as (selector list, declarations), ignoring at-rule blocks.

    Assertions below resolve declarations *through* the selector list rather than
    matching rule text, so the shell can be consolidated onto shared selectors
    without silently rewriting what the tests actually guarantee.
    """
    source = source if source is not None else THEME.read_text(encoding="utf-8")
    source = re.sub(r"@media[^{]*\{(?:[^{}]|\{[^}]*\})*\}", "", source)
    return [(sel.strip(), body) for sel, body in RULE.findall(source)]


def split_selectors(selectors):
    """Split a selector list on top-level commas only.

    `:is(p,ul,ol,h4)` contains commas that do not separate selectors.
    """
    parts, depth, current = [], 0, ""
    for char in selectors:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        if char == "," and depth == 0:
            parts.append(current.strip())
            current = ""
            continue
        current += char
    if current.strip():
        parts.append(current.strip())
    return parts


def declarations_for(selector, source=None):
    """Every declaration that applies to `selector`, in cascade order."""
    found = []
    for selectors, body in stylesheet(source):
        if selector in split_selectors(selectors):
            found.append(body)
    return ";".join(found)


class SharedContractDocsTests(unittest.TestCase):
    def test_shared_lifecycle_rules_live_in_the_skill(self):
        source = SKILL.read_text(encoding="utf-8")
        for rule in (
            "## Shared artifact contract",
            "**Output and safety**",
            "**Shared shell**",
            "**Submission**",
            "**Completion**",
        ):
            self.assertIn(rule, source)

    def test_completion_uses_zed_clickable_loopback_link(self):
        source = SKILL.read_text(encoding="utf-8")
        self.assertIn("scripts/artifact-url.sh", source)
        self.assertIn("BROWSER_URL", source)
        self.assertNotIn("absolute `file:///…`", source)

    def test_type_references_do_not_repeat_shared_lifecycle_rules(self):
        duplicated = (
            ".agents/.tmp/MM-DD_<initiative>",
            "receiver pre-flight",
            "bottom-left Send / copy",
            "native local-file opener",
        )
        for path in REFERENCES:
            source = path.read_text(encoding="utf-8")
            for rule in duplicated:
                self.assertNotIn(rule, source, f"{path.name} repeats {rule!r}")

    def test_shared_shell_keeps_submission_in_the_sidebar(self):
        shell = declarations_for(".artifact-shell")
        self.assertIn("display:grid", shell)
        self.assertIn("max-width:none", shell)
        self.assertIn(".artifact-sidebar .artifact-submit", THEME.read_text(encoding="utf-8"))
        self.assertNotIn(".submitbar", (ROOT / "references" / "inspect.md").read_text(encoding="utf-8"))

    def test_every_page_frame_shares_one_implementation(self):
        """`.shell`, `.digest` and `.artifact-shell` are three names for one frame.

        They used to be three separate implementations, which is why a layout fix
        landed on one and missed the others. Keeping the frame, rail and canvas on
        shared selectors is what makes a fix land once.
        """
        source = THEME.read_text(encoding="utf-8")
        for frame in (".shell", ".digest", ".artifact-shell"):
            self.assertIn("display:grid", declarations_for(frame, source))
            self.assertIn("--canvas", declarations_for(frame, source))
        for rail in (".sidebar", ".digest-sidebar", ".artifact-sidebar"):
            self.assertIn("position:sticky", declarations_for(rail, source))
        for canvas in (".main", ".digest-main", ".artifact-main"):
            self.assertIn("max-width:var(--canvas)", declarations_for(canvas, source))
        shared = [sels for sels, _ in stylesheet(source) if len(split_selectors(sels)) > 1 and ".digest-sidebar" in sels]
        self.assertTrue(shared, "the rail must be defined on a shared selector list")

    def test_printing_drops_the_rail_on_every_frame(self):
        """One print rule must cover all three frames.

        The digest previously had no print rule at all, so a printed digest kept its
        rail and two-column grid. The print block must also come after the shared
        shell rules, or same-specificity screen rules override it.
        """
        source = THEME.read_text(encoding="utf-8")
        prints = [i for i, line in enumerate(source.splitlines()) if line.startswith("@media print")]
        self.assertEqual(1, len(prints), "there must be exactly one print block")
        shell_rule = next(i for i, line in enumerate(source.splitlines()) if line.startswith(".shell,.digest,.artifact-shell"))
        self.assertGreater(prints[0], shell_rule, "print rules must come after the shared shell rules")
        block = source[source.index("@media print"):]
        for rail in (".sidebar", ".digest-sidebar", ".artifact-sidebar"):
            self.assertIn(rail, block)
        for grid in (".digest-grid", ".artifact-grid"):
            self.assertIn(grid, block)

    def test_wide_cards_are_never_narrower_than_regular_cards(self):
        """A `.wide` card must span the grid AND fill it.

        Capping `.wide` with its own `max-width` made it render *narrower* than a
        regular two-column card and stranded a large empty gutter on the right.
        Prose inside a wide card is bounded by `--measure` instead, so tables,
        code panes and comparisons can still use the full span.
        """
        source = THEME.read_text(encoding="utf-8")
        self.assertIn("--workbench:", source)
        for card in (".digest-card.wide", ".artifact-card.wide"):
            body = declarations_for(card, source)
            self.assertIn("grid-column:1/-1", body)
            self.assertNotIn("max-width", body)
            self.assertIn(
                "max-width:var(--measure)",
                declarations_for(card + " :is(p,ul,ol,h4)", source),
            )
        for frame in (".digest", ".artifact-shell"):
            self.assertIn("--canvas:var(--workbench)", declarations_for(frame, source))

    def test_sidebar_keeps_send_reachable_on_short_viewports(self):
        """The rail is `height:100vh`; a long index must scroll, not push Send off-screen.

        The scroll rule cannot depend on `.artifact-index` alone: `digest.md` rails are
        also written as a bare `<nav>`/`<ol>`, and with `overflow:hidden` on the rail
        those get silently clipped with Send stranded below the fold.
        """
        source = THEME.read_text(encoding="utf-8")
        self.assertIn("overflow:hidden", declarations_for(".digest-sidebar", source))
        scroller = next(
            sels for sels, body in stylesheet(source)
            if "overflow-y:auto" in body and "flex:1 1 auto" in body
        )
        for selector in (".digest-sidebar>nav", ".digest-sidebar>ol", ".artifact-index"):
            self.assertIn(selector, scroller)
        pinned = next(sels for sels, body in stylesheet(source) if body.strip() == "flex:0 0 auto")
        for selector in (".digest-sidebar .digest-submit", ".artifact-submit"):
            self.assertIn(selector, pinned)


if __name__ == "__main__":
    unittest.main()
