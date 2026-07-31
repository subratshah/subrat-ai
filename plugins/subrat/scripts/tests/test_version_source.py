from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from plugin_maintenance import (
    check_versions,
    load_version,
    write_version_projections,
)


PLUGIN_ROOT = Path(__file__).resolve().parents[2]


class VersionSourceTests(unittest.TestCase):
    def test_version_file_is_valid_and_catalog_does_not_duplicate_it(self) -> None:
        self.assertEqual(
            load_version(),
            (PLUGIN_ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        )
        catalog = json.loads(
            (PLUGIN_ROOT / "skill-catalog.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("version", catalog)

    def test_invalid_version_file_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "VERSION"
            path.write_text("v3.0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SemVer X.Y.Z"):
                load_version(path)

    def test_writer_updates_only_manifest_version_fields(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = tuple(root / f"manifest-{number}.json" for number in range(4))
            for number, path in enumerate(paths):
                path.write_text(
                    json.dumps(
                        {
                            "name": f"host-{number}",
                            "version": "1.2.3",
                            "metadata": {"preserve": True},
                        },
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )

            write_version_projections("9.8.7", paths)

            for number, path in enumerate(paths):
                self.assertEqual(
                    json.loads(path.read_text(encoding="utf-8")),
                    {
                        "name": f"host-{number}",
                        "version": "9.8.7",
                        "metadata": {"preserve": True},
                    },
                )
            self.assertEqual(check_versions("9.8.7", paths), [])

    def test_check_reports_manifest_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(
                '{"name": "host", "version": "1.2.3"}\n', encoding="utf-8"
            )
            problems = check_versions("9.8.7", (path,))
            self.assertEqual(len(problems), 1)
            self.assertIn("VERSION requires '9.8.7'", problems[0].message)


if __name__ == "__main__":
    unittest.main()
