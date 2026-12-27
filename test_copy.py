"""Offline checks: python3 test_copy.py"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRIEF = (HERE / "brief.example.md").read_text(encoding="utf-8")
GOOD = "Each compartment has its own silicone seal."
LINT_BRIEF = BRIEF.replace("- must include: silicone seal\n", "")


def run(tool, *args, stdin="", **env):
    return subprocess.run([sys.executable, HERE / tool, *args], input=stdin, capture_output=True, text=True, env={**os.environ, **env})


def lint(text, *args, brief=LINT_BRIEF):
    with tempfile.NamedTemporaryFile("w", suffix=".md") as f:
        f.write(brief)
        f.flush()
        r = run("copylint", "-b", f.name, *args, stdin=text)
    return r.returncode, r.stdout


class Lint(unittest.TestCase):
    def test_clean(self):
        for text in (GOOD, "Rs 1,450. Back within 30 days, courier on us.", "1. Order it\n2. Pack lunch", "It isn't dishwasher proof on the bottom rack."):
            self.assertEqual(lint(text), (0, ""), text)

    def test_each_rule_fires(self):
        cases = {
            "ai-word": "Elevate lunch.", "jargon": "Utilize the lid.", "bloat": "Open it in order to eat.",
            "stock-line": "Look no further.", "stock-headline": "Morning light, bottled.",
            "not-x-but-y": "This isn’t a lunchbox. It’s a promise.", "no-no-just": "No leaks. No mess. Just lunch.",
            "self-answer": "The result? Dry books.", "dash": "Steel \u2014 not plastic.", "fake-urgency": "Hurry, order today.",
            "empty-superlative": "The best lunchbox.", "shouting": "BUY THIS NOW, LAST CALL", "label": "**Headline:** Lunch",
            "markup": "**Lunch**", "placeholder": "Rated [score] by parents.", "banned": "A Leakproof box.",
            "unknown-number": "Holds 900 ml.", "long-sentence": "word " * 31 + ".", "empty": " \n",
        }
        for rule, text in cases.items():
            code, out = lint(text)
            self.assertEqual(code, 1, rule)
            self.assertIn(f" {rule}: ", out)

    def test_limits_follow_purpose(self):
        self.assertIn("too-long", lint("Buy this very nice steel lunchbox", "-p", "button")[1])
        self.assertEqual(lint("Buy the lunchbox", "-p", "button")[0], 0)

    def test_words_in_facts_are_allowed_but_banned_wins(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md") as f:
            f.write("## Facts\n- Seamless steel body\n- leakproof\n\n## Banned\n- leakproof\n- 100% safe\n")
            f.flush()
            self.assertEqual(run("copylint", "-b", f.name, stdin="Seamless steel body.").returncode, 0)
            self.assertIn("banned", run("copylint", "-b", f.name, stdin="Leakproof.").stdout)
            self.assertIn("unknown-number", run("copylint", "-b", f.name, stdin="100% steel.").stdout)

    def test_constraints(self):
        b = "## Constraints\n- max chars: 40\n- min words: 3\n- must include: free returns\n- British spelling\n"
        self.assertEqual(lint("Buy it with Free Returns", "-p", "button", brief=b), (0, ""))
        self.assertIn("too-short", lint("Free returns", brief=b)[1])
        self.assertIn("too-long", lint("Free returns " * 5, brief=b)[1])
        self.assertIn("missing", lint("Buy it right now", brief=b)[1])

    def test_raw_copy_is_not_evidence(self):
        self.assertIn("unknown-number", lint("Fresh for 12 hours.")[1])

    def test_missing_file_is_usage_error(self):
        self.assertEqual(run("copylint", "/no/such/file").returncode, 2)


class Pipeline(unittest.TestCase):
    def engine(self, writer, critic, brief=BRIEF, purpose="headline"):
        """Fake model: picks its reply by which prompt it was sent, and logs calls."""
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d, "fake.py")
            fake.write_text(
                "import sys, pathlib\n"
                f"log = pathlib.Path({str(Path(d, 'log'))!r}); p = sys.stdin.read()\n"
                "who = 'critic' if p.startswith('You are a sceptical') else 'writer'\n"
                "seen = log.read_text().split() if log.exists() else []\n"
                "log.write_text(' '.join(seen + [who]))\n"
                f"r = {{'writer': {writer!r}, 'critic': {critic!r}}}[who]\n"
                "print(r[min(seen.count(who), len(r) - 1)])\n"
            )
            r = run("copywriter", purpose, stdin=brief, COPY_LLM=f"'{sys.executable}' '{fake}'")
            log = Path(d, "log")
            return r, log.read_text().split() if log.exists() else []

    def test_pass(self):
        r, calls = self.engine([GOOD], ["ok\nPASS"])
        self.assertEqual((r.returncode, r.stdout, calls), (0, GOOD + "\n", ["writer", "critic"]))

    def test_lint_failure_skips_critic_then_recovers(self):
        r, calls = self.engine(["Elevate lunch.", GOOD], ["PASS"])
        self.assertEqual((r.returncode, r.stdout, calls), (0, GOOD + "\n", ["writer", "writer", "critic"]))

    def test_fails_closed(self):
        for verdict in ("FAIL", "It could PASS", "PASS\nbut fix the ending", "pass"):
            r, calls = self.engine([GOOD], [verdict])
            self.assertEqual((r.returncode, r.stdout, len(calls)), (1, "", 6), verdict)

    def test_thin_brief_never_reaches_the_model(self):
        r, calls = self.engine([GOOD], ["PASS"], brief="## Reader\nA parent\n## Facts\n<!-- none -->\n")
        self.assertEqual((r.returncode, r.stdout, calls), (3, "", []))
        self.assertIn("## Facts", r.stderr)

    def test_writer_can_ask(self):
        r, _ = self.engine(["NEEDS: Was the seal tested?"], ["PASS"])
        self.assertEqual((r.returncode, r.stdout), (3, ""))
        self.assertIn("Was the seal tested?", r.stderr)

    def test_engine_failure(self):
        for cmd in ("false", "true", "/no/such/engine"):
            self.assertEqual(run("copywriter", "headline", stdin=BRIEF, COPY_LLM=cmd).returncode, 2, cmd)

    def test_misspelt_section(self):
        r, calls = self.engine([GOOD], ["PASS"], brief=BRIEF + "\n## Constraint\n- max words: 3\n")
        self.assertEqual((r.returncode, r.stdout, calls), (2, "", []))

    def test_unknown_purpose(self):
        self.assertEqual(run("copywriter", "poem", stdin=BRIEF).returncode, 2)


if __name__ == "__main__":
    unittest.main()
