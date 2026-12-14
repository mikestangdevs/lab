import os
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from streamer.redact import BLOCK, Redactor, env_literals, redact_text  # noqa: E402

# FAKE test keys (never real)
ANT = "sk-ant-api03-FAKEfakeFAKE0123456789abcdefDEMOonly"
XAI = "xai-FAKE0000demo1111fake2222NOTREAL3333"
GHP = "ghp_FAKEdemo0123456789abcdefNOTREAL0000"
AWS = "AKIAFAKEDEMO0000TEST"
OAI = "sk-proj-FAKE_demo-0123456789abcdefghij"
JWT = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJkZW1vIn0.FAKEsignatureDEMO123"


def strip_ansi(s):
    return re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07", "", s)


def stream(chunks, r=None):
    r = r or Redactor()
    return "".join(r.feed(c) for c in chunks) + r.flush()


class PatternTests(unittest.TestCase):
    def test_each_key_family_masked_same_width(self):
        for key in (ANT, XAI, GHP, AWS, OAI, JWT, "sk_live_FAKEdemo1234567890", "xoxb-FAKE-1234567890-demo",
                    "AIzaFAKEdemo_0123456789abcdefghijklmnop", "github_pat_FAKE0123456789demo_abcdefXYZ"):
            line = f"KEY={key} done"
            out = redact_text(line)
            self.assertNotIn(key, out)
            self.assertEqual(len(out), len(line), key)
            self.assertIn(BLOCK * len(key), out, key)
            self.assertTrue(out.startswith("KEY=") and out.endswith(" done"))

    def test_bearer_token_only_token_masked(self):
        out = redact_text("Authorization: Bearer abcdefghijklmnop1234")
        self.assertEqual(out, "Authorization: Bearer " + BLOCK * 20)

    def test_email_and_ipv4(self):
        out = redact_text("mail dev.person@example.com from 10.20.30.40 v1.2.3 ok")
        self.assertNotIn("example.com", out)
        self.assertNotIn("10.20.30.40", out)
        self.assertIn("v1.2.3", out)

    def test_loopback_kept_by_default(self):
        self.assertEqual(redact_text("http://127.0.0.1:8787/v1"), "http://127.0.0.1:8787/v1")
        self.assertNotIn("127.0.0.1", redact_text("127.0.0.1", Redactor(redact_loopback=True)))

    def test_no_false_positive_on_words(self):
        for s in ("risk-assessment-tool-for-teams", "task-runner-configuration-v2", "the desk-mounted thing"):
            self.assertEqual(redact_text(s), s)

    def test_home_path_becomes_tilde_same_width(self):
        line = "cwd: /home/alice/lab/demo │"
        out = redact_text(line)
        self.assertTrue(out.startswith("cwd: ~/lab/demo "), out)
        self.assertEqual(len(out), len(line))
        self.assertTrue(out.endswith("│"))
        out2 = redact_text("/Users/bob/.zshrc")
        self.assertTrue(out2.startswith("~/.zshrc"))


class StreamingTests(unittest.TestCase):
    def test_key_split_across_chunks_every_position(self):
        line = f"ANTHROPIC_API_KEY={ANT}\r\n"
        for cut in range(1, len(line)):
            out = stream([line[:cut], line[cut:]])
            self.assertNotIn("FAKEfake", out, cut)
            self.assertEqual(out, f"ANTHROPIC_API_KEY={BLOCK * len(ANT)}\r\n", cut)

    def test_key_split_byte_by_byte(self):
        line = f"x {XAI} y"
        out = stream(list(line))
        self.assertEqual(out, f"x {BLOCK * len(XAI)} y")

    def test_prefix_flushed_by_idle_then_tail_arrives(self):
        r = Redactor()
        a = r.feed("key: sk-ant-api03-FAKE")
        a += r.flush()  # idle flush: wrapper does this after 20ms of silence
        b = r.feed("fakeFAKE0123456789 end") + r.flush()
        self.assertNotIn("fakeFAKE0123", a + b)
        self.assertIn(BLOCK * len("fakeFAKE0123456789"), b)

    def test_ansi_sgr_interleaved_inside_key(self):
        colored = "\x1b[38;5;208m" + ANT[:10] + "\x1b[1m" + ANT[10:25] + "\x1b[0m\x1b[32m" + ANT[25:] + "\x1b[0m"
        out = stream([colored])
        self.assertNotIn("FAKEfake", strip_ansi(out))
        self.assertEqual(strip_ansi(out), BLOCK * len(ANT))
        self.assertIn("\x1b[38;5;208m", out)  # escapes preserved

    def test_ansi_interleaved_and_chunk_split_inside_escape(self):
        colored = "pre \x1b[31m" + GHP[:7] + "\x1b[0m" + GHP[7:] + " post"
        for cut in range(1, len(colored)):
            out = stream([colored[:cut], colored[cut:]])
            self.assertEqual(strip_ansi(out), "pre " + BLOCK * len(GHP) + " post", cut)

    def test_cursor_move_separates_tokens(self):
        # 'abc' then a cursor move then a key: must still match with its boundary
        out = stream(["abc\x1b[2;5H", ANT])
        self.assertEqual(strip_ansi(out), "abc" + BLOCK * len(ANT))

    def test_osc_hyperlink_with_email(self):
        s = "\x1b]8;;mailto:dev.person@example.com\x07dev.person@example.com\x1b]8;;\x07"
        out = stream([s])
        self.assertNotIn("dev.person@example.com", strip_ansi(out))

    def test_tui_rerender_redraws_masked_again(self):
        frame = f"\x1b[2K\x1b[1G│ {ANT} │"
        out = stream([frame, "\x1b[1A", frame, "\x1b[1A", frame])
        self.assertNotIn("FAKE", out)
        self.assertEqual(out.count(BLOCK * len(ANT)), 3)

    def test_utf8_and_box_drawing_untouched(self):
        s = "╭──────╮\r\n│ ✻ hi │\r\n╰──────╯"
        self.assertEqual(stream([s[:5], s[5:]]), s)


class CountTests(unittest.TestCase):
    def test_distinct_counts_values_not_detectors(self):
        r = Redactor(literals=[ANT, XAI])
        stream([f"A={ANT}\nB={XAI}\nC={ANT}\n"], r)
        self.assertEqual(r.distinct, 2)


class LiteralTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(os.environ.get("TMPDIR", "/tmp")) / f"streamer-test-{os.getpid()}"
        self.d.mkdir(exist_ok=True)
        (self.d / ".env").write_text(
            "# FAKE\nDB_PASSWORD=hunter2-but-longer-FAKE\nAPI_BASE_URL=http://localhost:8787\n"
            "export SESSION_SECRET='zq9-FAKE-custom-secret-77'\nDEBUG=true\n")

    def test_env_literals_secret_values_only(self):
        lits = env_literals(self.d)
        self.assertIn("hunter2-but-longer-FAKE", lits)
        self.assertIn("zq9-FAKE-custom-secret-77", lits)
        self.assertNotIn("http://localhost:8787", lits)
        self.assertNotIn("true", lits)

    def test_custom_secret_without_known_prefix(self):
        r = Redactor(literals=env_literals(self.d))
        out = stream(["pw is hunter2-but-", "longer-FAKE!"], r)
        self.assertEqual(out, "pw is " + BLOCK * 23 + "!")

    def test_partial_repaint_fragment_of_literal(self):
        r = Redactor(literals=env_literals(self.d))
        out = stream(["\x1b[3;20H", "custom-secret-77"], r)  # diff renderer repaints the tail only
        self.assertNotIn("custom-secret", strip_ansi(out))


if __name__ == "__main__":
    unittest.main()
