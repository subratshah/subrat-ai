import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "validate_plan_artifact.py"
SPEC = importlib.util.spec_from_file_location("validate_plan_artifact", SCRIPT)
validator = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = validator
SPEC.loader.exec_module(validator)


class ArtifactValidatorTests(unittest.TestCase):
    def test_accepts_safe_self_contained_artifact(self):
        html = """<!doctype html><html><head>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'sha256-a'; script-src 'sha256-b'">
<style>body{color:white}</style></head><body><main></main>
<script id="plan-data" type="application/octet-stream">eyJzY2hlbWFfdmVyc2lvbiI6Mn0=</script><script>void 0</script>
</body></html>"""
        self.assertEqual([], validator.validate_html(html))

    def test_rejects_external_resources_iframes_and_unsafe_dom_apis(self):
        html = """<html><head><link href="https://example.com/x.css"></head><body>
<iframe src="child.html"></iframe><script id="plan-data">e30=</script>
<script>node.innerHTML = value; fetch('/data')</script></body></html>"""
        errors = validator.validate_html(html)
        self.assertTrue(any("external resource" in error for error in errors), errors)
        self.assertTrue(any("iframe" in error for error in errors), errors)
        self.assertTrue(any("unsafe DOM API" in error for error in errors), errors)
        self.assertTrue(any("network API" in error for error in errors), errors)

    def test_cli_reports_invalid_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.html"
            path.write_text("<html><iframe></iframe></html>", encoding="utf-8")
            self.assertNotEqual(0, validator.main([str(path)]))


if __name__ == "__main__":
    unittest.main()
