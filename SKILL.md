---
name: jxe-copywriter
description: Use when writing, rewriting or reviewing words a customer will read - headlines, buttons, product pages, offers, guarantees, errors, emails, messages, ads, hooks, captions - or when copy sounds AI-written, generic, overclaimed or off-voice.
---

# Copywriter

One brief in, one piece of copy out. Truth is enforced. Everything else is judged by the principles in `principles.md`. Read that page first: it explains every finding you will get back.

Commands live beside this file. Always run them via `uv run` by full path (not direct `.venv` or `python3`).

## Steps

1. **Pick the purpose.** `uv run /path/to/copywriter -l` lists them with the job each one does. One slot is one purpose: a hero is `headline`, then `subhead`, then `button`.
2. **Write the brief** in the shape of `brief.example.md`.
   - `Reader`, `Awareness`: who they are and what they already know. This decides how the copy opens, so it matters most.
   - `Customer words`: what buyers actually say, copied exactly. This improves the copy more than anything else in the brief. Look in the user's reviews, support messages, survey answers and call notes, then ask the user. Pick lines that name a moment, a cost or a workaround ("I put every box in a plastic bag now"). If there are none, leave it out: invented quotes give you invented customers.
   - `Heard before`: what rivals already promise this reader, so the copy does not repeat it.
   - `Facts`: word for word from the user or their files, with sources and limits.
   - `Raw copy`, `Samples`, `Constraints`, `Banned`: whatever the user gave you.
   - `Context`: copy already written for the same page, so slots carry on from each other.
3. **Run it.** `uv run /path/to/copywriter PURPOSE < brief.md`. Allow up to three minutes. Independent slots can run in parallel; a subhead needs its headline first.
4. **Act on the exit code.**

| Exit | Meaning | Do |
|---|---|---|
| 0 | Safe to publish, copy on stdout | Use it. Any `EDIT` lines on stderr are advice: weigh them against the principles, and pass on the ones that matter |
| 1 | Every draft was blocked | Read the `BLOCK` lines. Usually a fact is missing or two constraints clash. Fix the brief, run again |
| 2 | Usage or engine failure | Fix the command or `COPY_LLM` |
| 3 | Facts missing | Look for the answer in the user's files, then ask the user |

Facts come from the user or their files. A number, result, review or policy you supplied yourself is a false claim with their name on it.

If you edit the copy by hand, run `uv run /path/to/copylint -p PURPOSE -b brief.md FILE` on it again.

## Reviewing existing copy

Run `uv run /path/to/copylint` on it, then apply `critic.md` with `principles.md` in a fresh context that did not write it.

## No engine available

Follow `write.md` with `principles.md`, run `uv run /path/to/copylint`, then have a fresh context apply `critic.md`. If you cannot get a fresh context, say the copy had no independent review.
