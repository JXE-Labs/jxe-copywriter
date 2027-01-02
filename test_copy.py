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
            "grade-level": "Comprehensive methodological frameworks facilitate organizational transformation.",
        }
        blocking = {"label", "markup", "placeholder", "fake-urgency", "banned", "unknown-number", "empty", "grade-level"}
        for rule, text in cases.items():
            code, out = lint(text)
            level = "BLOCK" if rule in blocking else "EDIT"
            self.assertIn(f" {level}: {rule}: ", out)
            self.assertEqual(code, int("BLOCK" in out), rule)

    def test_disguised_bans_and_spelled_figures(self):
        b = "## Facts\n- 84% of 32 people agreed after twenty-four hours\n## Banned\n- clinically proven\n- spill-proof\n"
        for text in ("Clinically-proven.", "Clinically  proven.", "Spillproof.", "Spill proof."):
            self.assertIn("BLOCK: banned", lint(text, brief=b)[1], text)
        for text in ("Ninety percent agreed.", "Nine out of ten agreed.", "Lasts fifteen hours.", "Ninety-nine users."):
            self.assertIn("BLOCK: unknown-number", lint(text, brief=b)[1], text)
        for text in ("84 percent agreed.", "Eighty-four percent said yes. All thirty-two kids in the room had a turn.", "24 hours later.", "One use, ten fingers."):
            self.assertEqual(lint(text, brief=b), (0, ""), text)

    def test_ratio_does_not_pass_on_a_matching_price(self):
        self.assertIn("BLOCK: unknown-number", lint("Nine out of ten agreed.", brief="## Facts\n- $9 a month\n")[1])

    def test_limits_follow_purpose(self):
        self.assertIn("too-long", lint("Buy this very nice steel lunchbox", "-p", "button")[1])
        self.assertEqual(lint("Buy the lunchbox", "-p", "button")[0], 0)

    def test_words_in_facts_are_allowed_but_banned_wins(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md") as f:
            f.write("## Facts\n- Seamless steel body\n- leakproof\n\n## Banned\n- leakproof\n- 100% safe\n")
            f.flush()
            self.assertEqual(run("copylint", "-b", f.name, stdin="It has a seamless steel body.").returncode, 0)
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

    def test_lint_block_skips_critic_then_recovers(self):
        r, calls = self.engine(["Holds 900 ml.", GOOD], ["PASS"])
        self.assertEqual((r.returncode, r.stdout, calls), (0, GOOD + "\n", ["writer", "writer", "critic"]))

    def test_blocks_fail_closed(self):
        for verdict in ('BLOCK: "x" | no fact | cut\nFAIL', 'BLOCK: "x" | no fact | cut\nPASS', "FAIL", "It could PASS", "PASS\nbut fix the ending"):
            r, calls = self.engine([GOOD], [verdict])
            self.assertEqual((r.returncode, r.stdout, len(calls)), (1, "", 6), verdict)
            self.assertIn("NOT safe to publish", r.stderr)

    def test_edits_get_one_revision_then_ship_with_notes(self):
        edit = 'EDIT: "x" | dull | sharpen\nPASS'
        r, calls = self.engine(["Draft one.", "Draft two.", "Draft three."], [edit], brief=LINT_BRIEF)
        self.assertEqual((r.returncode, r.stdout, len(calls)), (0, "Draft two.\n", 4))
        self.assertIn('EDIT: "x"', r.stderr)

    def test_polish_that_breaks_the_truth_falls_back(self):
        r, _ = self.engine(["Draft one.", "Holds 900 ml.", "Draft three."], ['EDIT: "x" | dull | sharpen\nPASS'], brief=LINT_BRIEF)
        self.assertEqual((r.returncode, r.stdout), (0, "Draft one.\n"))

    def test_house_size_advises_and_constraint_binds(self):
        long = "Each compartment has its own silicone seal and that is the whole of the story"
        self.assertEqual(self.engine([long], ["PASS"])[0].stdout, long + "\n")
        r, _ = self.engine([long], ["PASS"], brief=BRIEF.replace("## Constraints\n", "## Constraints\n- max words: 9\n"))
        self.assertEqual((r.returncode, r.stdout), (1, ""))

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

    def test_customer_words_are_not_evidence(self):
        b = "## Facts\n- One seal\n## Customer words\n- \"lost 40 books\"\n"
        self.assertIn("unknown-number", lint("40 books saved.", brief=b)[1])

    def test_misspelt_section(self):
        r, calls = self.engine([GOOD], ["PASS"], brief=BRIEF + "\n## Constraint\n- max words: 3\n")
        self.assertEqual((r.returncode, r.stdout, calls), (2, "", []))

    def test_unknown_purpose(self):
        self.assertEqual(run("copywriter", "poem", stdin=BRIEF).returncode, 2)


if __name__ == "__main__":
    unittest.main()
