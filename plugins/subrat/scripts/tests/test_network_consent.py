import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "hooks" / "scripts"
MCP = {"tool_name": "mcp__sheets__update_values", "tool_input": {"range": "A1"}}
MCP_OTHER = {"tool_name": "mcp__sheets__update_values", "tool_input": {"range": "B2"}}
PUSH = {"tool_name": "Bash", "tool_input": {"command": "git push origin main"}}
PUSH_OTHER = {"tool_name": "Bash", "tool_input": {"command": "git push origin dev"}}


class NetworkConsentTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.env = {**os.environ, "TMPDIR": tmp.name, "TEMP": tmp.name, "TMP": tmp.name}
        self.env.pop("SUBRAT_ALLOW_NETWORK_WRITES", None)

    def hook(self, script, payload):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script)],
            input=json.dumps({"session_id": "t", **payload}),
            capture_output=True, text=True, env=self.env,
        ).returncode

    def allowed(self, call):
        return self.hook("block_network_writes.py", call) == 0

    def say(self, prompt):
        self.assertEqual(0, self.hook("grant_network_writes.py", {"prompt": prompt}))

    def test_plain_approval_opens_mcp_only(self):
        for reply in ("ok", "Yes, do it", "go ahead. Also fix my keyboard?"):
            with self.subTest(reply):
                self.say("!allow-writes:off")
                self.assertFalse(self.allowed(MCP))
                self.say(reply)
                self.assertTrue(self.allowed(MCP))
                self.assertTrue(self.allowed(MCP_OTHER))
                self.assertFalse(self.allowed(PUSH))

    def test_plain_approval_allows_one_identical_push(self):
        self.assertFalse(self.allowed(PUSH))
        self.say("ok")
        self.assertTrue(self.allowed(PUSH))
        self.assertFalse(self.allowed(PUSH))
        self.say("ok")
        self.assertFalse(self.allowed(PUSH_OTHER))

    def test_other_replies_do_not_approve(self):
        for reply in ("no", "ok wait", "yes but don\u2019t write", "ok what does this do?", "thanks"):
            with self.subTest(reply):
                self.assertFalse(self.allowed(MCP))
                self.say(reply)
                self.assertFalse(self.allowed(MCP))

    def test_approval_without_a_blocked_write_grants_nothing(self):
        self.say("ok")
        self.assertFalse(self.allowed(MCP))


if __name__ == "__main__":
    unittest.main()
