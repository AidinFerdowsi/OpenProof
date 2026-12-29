import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from openproof.install import SERVER, install, skill_bytes


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch.object(Path, "home", return_value=self.root))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.which = self.enterContext(patch("openproof.install.shutil.which", return_value="/bin/tool"))
        self.run = self.enterContext(patch("openproof.install.subprocess.run"))
        self.run.return_value = subprocess.CompletedProcess([], 0)
        self.enterContext(patch("builtins.print"))

    def test_user_scoped_install_and_retry_for_both_clients(self):
        for client, folder in (("codex", ".agents"), ("claude", ".claude")):
            with self.subTest(client=client):
                install(client)
                path = self.root / folder / "skills/openproof/SKILL.md"
                self.assertEqual(path.read_bytes(), skill_bytes())
                flags = ["--scope", "user", "--transport", "stdio"] if client == "claude" else []
                self.assertEqual(self.run.call_args.args[0], [client, "mcp", "add", *flags, "openproof", "--", *SERVER])
                if client == "codex":
                    config = self.root / ".codex/config.toml"
                    config.parent.mkdir()
                    config.write_text('[mcp_servers.openproof]\ncommand = "uvx"\nargs = ' + json.dumps(SERVER[1:]))
                else:
                    config = self.root / ".claude.json"
                    config.write_text(json.dumps({"mcpServers": {"openproof": {"command": "uvx", "args": SERVER[1:]}}}))
                self.run.reset_mock()
                install(client)
                self.assertEqual(self.run.call_count, 1)
                self.assertEqual(self.run.call_args.args[0][0], "gh")

    def test_conflicting_server_or_custom_skill_stays_intact(self):
        config = self.root / ".claude.json"
        contents = '{"mcpServers":{"openproof":{"command":"custom"}}}'
        config.write_text(contents)
        with self.assertRaisesRegex(ValueError, "existing openproof server"):
            install("claude")
        self.assertEqual(config.read_text(), contents)
        self.assertFalse((self.root / ".claude").exists())
        custom = self.root / ".agents/skills/openproof/SKILL.md"
        custom.parent.mkdir(parents=True)
        custom.write_text("custom skill")
        with self.assertRaisesRegex(ValueError, "existing skill"):
            install("codex")
        self.assertEqual(custom.read_text(), "custom skill")
        self.assertTrue(all(call.args[0][0] == "gh" for call in self.run.call_args_list))

    def test_preflight_stops_before_writing(self):
        self.which.side_effect = lambda cmd: None if cmd == "gh" else "/bin/tool"
        with self.assertRaisesRegex(ValueError, "gh"):
            install("codex")
        self.run.assert_not_called()
        self.which.side_effect = None
        self.run.return_value = subprocess.CompletedProcess([], 1)
        with self.assertRaisesRegex(ValueError, "gh auth login"):
            install("claude")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_registration_failure_can_be_retried(self):
        self.run.side_effect = [subprocess.CompletedProcess([], 0), subprocess.CalledProcessError(1, "codex")]
        with self.assertRaises(subprocess.CalledProcessError):
            install("codex")
        self.assertFalse((self.root / ".agents").exists())
        self.run.side_effect = None
        install("codex")
        self.assertTrue((self.root / ".agents/skills/openproof/SKILL.md").is_file())
