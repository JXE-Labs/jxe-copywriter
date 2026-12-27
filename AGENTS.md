# jxe-copywriter

To write copy, follow `SKILL.md`. To change this repo, read on.

- Two commands, Python 3 standard library only. `copylint` checks text. `copywriter` runs draft, lint and review.
- stdout carries the result and nothing else. Notes go to stderr. Exit codes are the interface.
- Fail closed: no copy on stdout unless lint and critic both pass.
- Brand-agnostic: brand facts, voice and banned words arrive in the brief. Never add them here.
- Rules a regex can decide go in `tells.tsv`. Limits and jobs go in `purposes.tsv`. Judgement goes in `write.md` and `critic.md`. Each rule lives in one place.
- Add a tell only after seeing it in real output, with a case in `test_copy.py`.
- Run `python3 test_copy.py` before every commit. It makes no model calls.
