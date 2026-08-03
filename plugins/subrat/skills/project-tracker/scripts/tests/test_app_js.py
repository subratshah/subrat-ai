import json
import shutil
import subprocess
import unittest
from pathlib import Path


APP_JS = Path(__file__).resolve().parents[2] / "assets" / "app.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for app.js contract tests")
class AppJsContractTests(unittest.TestCase):
    def run_expression(self, expression):
        script = f"""
          const api = require({json.dumps(str(APP_JS))});
          const result = ({expression});
          process.stdout.write(JSON.stringify(result));
        """
        completed = subprocess.run(
            ["node", "-e", script],
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(completed.stdout)

    def test_reads_only_supported_query_facets(self):
        self.assertEqual(
            {"status": "blocked", "source": "jira"},
            self.run_expression(
                "api.readFilterState('?status=blocked&source=jira&ignored=value')"
            ),
        )
        self.assertEqual(
            {},
            self.run_expression("api.readFilterState('?status=unknown&source=teams')"),
        )

    def test_rewrites_only_local_tracker_links(self):
        expression = """[
          api.rewriteTrackerHref('tasks.html#T1', {status: 'blocked', source: 'jira'}),
          api.rewriteTrackerHref('https://example.com/tasks.html', {status: 'blocked'}),
          api.rewriteTrackerHref('#T1', {status: 'blocked'})
        ]"""
        self.assertEqual(
            [
                "tasks.html?status=blocked&source=jira#T1",
                "https://example.com/tasks.html",
                "#T1",
            ],
            self.run_expression(expression),
        )

    def test_combines_status_and_source_facets(self):
        self.assertTrue(
            self.run_expression(
                "api.rowMatchesFilters('at_risk', 'slack', "
                "{status: 'open,at_risk,fyi', source: 'slack'})"
            )
        )
        self.assertFalse(
            self.run_expression(
                "api.rowMatchesFilters('at_risk', 'github', "
                "{status: 'open,at_risk,fyi', source: 'slack'})"
            )
        )

    def test_accepts_each_status_callout_filter_value(self):
        self.assertEqual(
            ["blocked", "open,at_risk,fyi", "in_progress", "done,resolved"],
            self.run_expression(
                "['blocked', 'open,at_risk,fyi', 'in_progress', 'done,resolved']"
                ".map(value => api.normalizeFacetValue('status', value))"
            ),
        )

    def test_status_callout_clears_every_other_facet(self):
        self.assertEqual(
            {"status": "blocked"},
            self.run_expression("api.statusCalloutState('blocked')"),
        )

    def test_status_callouts_link_only_to_filtered_tasks(self):
        self.assertEqual(
            [
                "tasks.html?status=blocked",
                "tasks.html?status=open%2Cat_risk%2Cfyi",
                "tasks.html?status=in_progress",
                "tasks.html?status=done%2Cresolved",
                None,
            ],
            self.run_expression(
                "['blocked', 'open,at_risk,fyi', 'in_progress', 'done,resolved', 'invalid']"
                ".map(value => api.statusCalloutHref(value))"
            ),
        )


if __name__ == "__main__":
    unittest.main()
