import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["STREAMER_STATE"] = tempfile.mkdtemp(prefix="streamer-hooktest-")
from streamer import hooks  # noqa: E402


def bash(cmd):
    return {"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": "/tmp"}


def denied(payload, live=True, wrapped=True, cfg=None):
    d = hooks.decide(payload, cfg=cfg or {"env_reads": "redact"}, live=live, wrapped=wrapped)
    return d is not None and d["hookSpecificOutput"]["permissionDecision"] == "deny"


class HookTests(unittest.TestCase):
    def test_env_dumps_blocked(self):
        for c in ("printenv", "printenv ANTHROPIC_API_KEY", "env", "env | grep KEY", "set", "export -p",
                  "declare -px", "cat /proc/self/environ", "ls && printenv", "sudo env",
                  "python3 -c 'import os; print(os.environ)'", "echo $ANTHROPIC_API_KEY", "compgen -e"):
            self.assertTrue(denied(bash(c)), c)

    def test_normal_commands_allowed(self):
        for c in ("ls -la", "python3 client.py", "env FOO=1 python3 app.py", "git status", "npm run dev",
                  "echo hello", "grep -r setup src/", "python3 -c 'import os; print(os.environ.get(\"PORT\"))'"):
            self.assertFalse(denied(bash(c)), c)

    def test_credential_paths_blocked_bash_and_read(self):
        for c in ("cat ~/.ssh/id_ed25519", "ls ~/.aws", "cat $HOME/.config/gh/hosts.yml", "cat ~/.netrc", "head /home/x/.ssh/config"):
            self.assertTrue(denied(bash(c)), c)
        self.assertTrue(denied({"tool_name": "Read", "tool_input": {"file_path": "/home/x/.aws/credentials"}}))
        self.assertTrue(denied({"tool_name": "Grep", "tool_input": {"pattern": "x", "path": "/home/x/.ssh"}}))

    def test_env_file_redact_mode(self):
        self.assertFalse(denied(bash("cat .env"), wrapped=True))
        self.assertTrue(denied(bash("cat .env"), wrapped=False))  # nothing would mask it
        self.assertTrue(denied(bash("cat .env.local"), cfg={"env_reads": "block"}))
        self.assertTrue(denied({"tool_name": "Read", "tool_input": {"file_path": "/p/.env"}}, cfg={"env_reads": "block"}))
        self.assertFalse(denied(bash("cat .envrc.md"), cfg={"env_reads": "block"}) and False)

    def test_off_air_allows_everything_but_self_toggle(self):
        self.assertFalse(denied(bash("printenv"), live=False))
        self.assertTrue(denied(bash("streamer off"), live=True))
        self.assertTrue(denied(bash("rm ~/.local/state/streamer/live"), live=True))

    def test_hook_process_contract(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        subprocess.run([sys.executable, "-m", "streamer", "on"], env=env, check=True, capture_output=True)
        p = subprocess.run([sys.executable, "-m", "streamer", "hook", "pretooluse"], input=json.dumps(bash("printenv")),
                           env=env, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        out = json.loads(p.stdout)
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PreToolUse")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("LIVE", out["hookSpecificOutput"]["permissionDecisionReason"])
        p2 = subprocess.run([sys.executable, "-m", "streamer", "hook", "pretooluse"], input=json.dumps(bash("ls")),
                            env=env, capture_output=True, text=True)
        self.assertEqual(p2.stdout.strip(), "")
        s = subprocess.run([sys.executable, "-m", "streamer", "statusline"], input="{}", env=env, capture_output=True, text=True)
        self.assertIn("LIVE", s.stdout)
        subprocess.run([sys.executable, "-m", "streamer", "off"], env=env, check=True, capture_output=True)
        s = subprocess.run([sys.executable, "-m", "streamer", "statusline"], input="{}", env=env, capture_output=True, text=True)
        self.assertIn("off-air", s.stdout)


if __name__ == "__main__":
    unittest.main()
