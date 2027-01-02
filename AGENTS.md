# jxe-copywriter

To write copy, follow `SKILL.md`. To change this repo, read on.

- Two commands, Python 3 with `textstat` (`pyproject.toml`). `copylint` checks text. `copywriter` runs draft, lint and review.
- stdout carries the result and nothing else. Notes go to stderr. Exit codes are the interface.
- Truth fails closed: no copy on stdout while a `BLOCK` stands or the review is unclear. Craft never blocks: an `EDIT` earns one revision, then ships as a note.
- Before adding a step or a longer prompt, compare it blind against the current version. `SOURCES.md` lists what was tried and dropped.
- Before adding a rule, ask which principle it serves. If `principles.md` already covers it, sharpen that line instead.
- Brand-agnostic: brand facts, voice and banned words arrive in the brief. Never add them here.
- Rules a regex can decide go in `tells.tsv`. Limits and jobs go in `purposes.tsv`. Judgement goes in `principles.md`, which the writer and critic share. `write.md` and `critic.md` hold only their own task. Each rule lives in one place.
- Add a tell only after seeing it in real output, with a case in `test_copy.py`.
- Always run via `uv run` (e.g. `uv run python3 test_copy.py`, `uv run ./copylint`), not direct `.venv` or `python3`. Run `uv run python3 test_copy.py` before every commit. It makes no model calls.
