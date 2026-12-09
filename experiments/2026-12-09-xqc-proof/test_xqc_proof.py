import importlib.util, json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPT = os.path.join(HERE, "xqc-proof.py")
spec = importlib.util.spec_from_file_location("xqc", SCRIPT); xqc = importlib.util.module_from_spec(spec); spec.loader.exec_module(xqc)

def run(args, payload, env=None):
    e = dict(os.environ, XQC_STATE_DIR=tempfile.mkdtemp(), HOME=tempfile.mkdtemp(), COLUMNS="80"); e.update(env or {})
    return subprocess.run([sys.executable, SCRIPT] + args, input=json.dumps(payload), capture_output=True, text=True, env=e, stdin=None)

PLAN = {"session_id": "s", "cost": {"total_cost_usd": 0.42}, "fast_mode": False, "rate_limits": {"seven_day": {"used_percentage": 12}}}
FAST = {"session_id": "s", "cost": {"total_cost_usd": 564.40}, "fast_mode": True, "rate_limits": {"seven_day": {"used_percentage": 0}}}

class T(unittest.TestCase):
    def test_plan_usage_is_calm(self):
        o = run([], PLAN).stdout
        self.assertIn("$0.42 burned", o); self.assertIn("12% weekly", o); self.assertIn("OK", o); self.assertNotIn("XQC ALERT", o)
        self.assertEqual(len(o.strip().splitlines()), 1)
    def test_over_threshold_banner(self):
        p = dict(PLAN, cost={"total_cost_usd": 120})
        o = run([], p).stdout
        self.assertIn("OVER LIMIT", o); self.assertGreaterEqual(len(o.splitlines()), 7); self.assertIn("XQC ALERT", o)
    def test_fast_mode_extra_credits(self):
        o = run([], FAST).stdout
        self.assertIn("FAST+EXTRA CREDITS", o); self.assertIn("0% weekly", o)
    def test_fast_from_transcript(self):
        f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
        f.write(json.dumps({"message": {"usage": {"speed": "fast"}}}) + "\n"); f.close()
        p = {"session_id": "t", "transcript_path": f.name, "cost": {"total_cost_usd": 1}, "rate_limits": {"seven_day": {"used_percentage": 0}}}
        self.assertIn("FAST+EXTRA CREDITS", run([], p).stdout)
    def test_garbage_stdin_does_not_crash(self):
        r = subprocess.run([sys.executable, SCRIPT], input="not json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0); self.assertIn("burned", r.stdout)
    def test_hook_reads_statusline_state_and_blocks(self):
        env = dict(XQC_STATE_DIR=tempfile.mkdtemp(), HOME=tempfile.mkdtemp())
        run([], FAST, env)
        h = run(["--hook"], {"session_id": "s", "hook_event_name": "Stop"}, env)
        out = json.loads(h.stdout); self.assertIn("XQC ALERT", out["systemMessage"]); self.assertIn("terminalSequence", out)
        b = run(["--hook", "--block"], {"session_id": "s"}, env)
        self.assertEqual(json.loads(b.stdout)["continue"], False)
    def test_hook_quiet_under_threshold(self):
        self.assertEqual(run(["--hook"], PLAN).stdout.strip(), "")
    def test_install_merges_and_keeps_existing(self):
        home = tempfile.mkdtemp(); os.makedirs(home + "/.claude")
        json.dump({"statusLine": {"type": "command", "command": "mine.sh"}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x"}]}]}}, open(home + "/.claude/settings.json", "w"))
        subprocess.run([sys.executable, SCRIPT, "--install"], env=dict(os.environ, HOME=home), capture_output=True)
        with open(home + "/.claude/settings.json") as f: s = json.load(f)
        self.assertEqual(s["statusLine"]["command"], "mine.sh"); self.assertEqual(len(s["hooks"]["Stop"]), 2); self.assertIn("PostToolUse", s["hooks"])
    def test_demo_frames_fit_and_hit_the_numbers(self):
        for t in (0, 3, 5.8, 6.1, 6.23, 13):
            cv = xqc.demo_canvas(t); self.assertEqual((len(cv.cells), len(cv.cells[0])), (26, 62))
        txt = lambda cv: "\n".join("".join(c[0] for c in r) for r in cv.cells)
        self.assertEqual(xqc.demo_payload(6.1)["cost"]["total_cost_usd"], 564.40); self.assertIn("0% WEEKLY LIMIT", txt(xqc.demo_canvas(6.1)))
        self.assertIn("$0.", txt(xqc.demo_canvas(1)))
if __name__ == "__main__":
    unittest.main(verbosity=2)
