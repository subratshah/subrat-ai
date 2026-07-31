from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

from routing import MODE_KEYS, load_vocabulary, validate_catalogs


SCRIPT_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = SCRIPT_ROOT.parent


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class CatalogSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill_schema = load_json(SCRIPT_ROOT / "skill-catalog.schema.json")
        cls.agent_schema = load_json(SCRIPT_ROOT / "agent-catalog.schema.json")

    def test_schemas_encode_required_draft7_shapes(self) -> None:
        for schema, collection, record in (
            (self.skill_schema, "skills", "skill"),
            (self.agent_schema, "agents", "agent"),
        ):
            self.assertEqual(
                schema["$schema"], "http://json-schema.org/draft-07/schema#"
            )
            self.assertFalse(schema["additionalProperties"])
            self.assertEqual(schema["properties"][collection]["minItems"], 1)
            self.assertTrue(schema["properties"][collection]["uniqueItems"])

            definitions = schema["definitions"]
            record_schema = definitions[record]
            self.assertFalse(record_schema["additionalProperties"])
            self.assertEqual(
                set(record_schema["required"]), set(record_schema["properties"])
            )
            self.assertEqual(record_schema["properties"]["modes"]["minItems"], 1)
            self.assertTrue(record_schema["properties"]["modes"]["uniqueItems"])

            mode = definitions["mode"]
            self.assertFalse(mode["additionalProperties"])
            self.assertEqual(set(mode["required"]), MODE_KEYS)
            for key in (
                "intents",
                "accepts",
                "produces",
                "requiresArtifacts",
                "requiredCapabilities",
                "domains",
                "concerns",
            ):
                property_schema = mode["properties"][key]
                if "$ref" not in property_schema:
                    self.assertTrue(property_schema["uniqueItems"])
                    continue
                ref = property_schema["$ref"].rsplit("/", 1)[-1]
                target = definitions[ref]
                self.assertTrue(
                    target.get("uniqueItems")
                    or any(part.get("uniqueItems") for part in target.get("allOf", []))
                    or any(
                        definitions[
                            part["$ref"].rsplit("/", 1)[-1]
                        ].get("uniqueItems")
                        for part in target.get("allOf", [])
                        if "$ref" in part
                    )
                )
            for key in ("accepts", "produces"):
                ref = mode["properties"][key]["$ref"].rsplit("/", 1)[-1]
                self.assertIn({"minItems": 1}, definitions[ref]["allOf"])

    def test_skill_schema_requires_intents_except_for_internal_modes(self) -> None:
        condition = self.skill_schema["definitions"]["mode"]["allOf"][0]
        self.assertEqual(
            condition["if"]["properties"]["entrypoint"],
            {"not": {"const": "internal"}},
        )
        self.assertEqual(
            condition["then"]["properties"]["intents"]["minItems"], 1
        )

    def test_agent_schema_forces_read_only_internal_modes(self) -> None:
        properties = self.agent_schema["definitions"]["mode"]["properties"]
        self.assertEqual(properties["mutation"], {"const": "none"})
        self.assertEqual(properties["entrypoint"], {"const": "internal"})

    def test_real_catalogs_pass_stdlib_contract_validation(self) -> None:
        skills = load_json(PLUGIN_ROOT / "skill-catalog.json")
        agents = load_json(PLUGIN_ROOT / "agent-catalog.json")
        vocabulary = load_vocabulary(PLUGIN_ROOT / "routing-vocabulary.json")
        self.assertEqual(validate_catalogs(skills, agents, vocabulary), [])

    @unittest.skipUnless(
        importlib.util.find_spec("jsonschema"), "optional jsonschema is not installed"
    )
    def test_real_catalogs_pass_json_schema_when_validator_is_available(self) -> None:
        import jsonschema

        jsonschema.Draft7Validator.check_schema(self.skill_schema)
        jsonschema.Draft7Validator.check_schema(self.agent_schema)
        jsonschema.validate(
            load_json(PLUGIN_ROOT / "skill-catalog.json"), self.skill_schema
        )
        jsonschema.validate(
            load_json(PLUGIN_ROOT / "agent-catalog.json"), self.agent_schema
        )


if __name__ == "__main__":
    unittest.main()
