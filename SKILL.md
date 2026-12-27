---
name: jxe-copywriter
description: Use when writing, rewriting or reviewing words a customer will read - headlines, buttons, product pages, offers, guarantees, errors, emails, messages, ads, hooks, captions - or when copy sounds AI-written, generic, overclaimed or off-voice.
---

# Copywriter

One brief in, one piece of copy out. Code decides whether it ships, not the writer.

Commands live beside this file. Run them by full path.

## Steps

1. **Pick the purpose.** `copywriter -l` lists them. One slot is one purpose: a hero is `headline`, then `subhead`, then `button`.
2. **Write the brief** in the shape of `brief.example.md`. Copy facts across word for word from what the user gave you. Put a draft to improve under `## Raw copy`, writing whose voice to match under `## Samples`, and every requirement under `## Constraints`. Put anything already written for the same page under `## Context`, so the slots do not repeat each other.
3. **Run it.** `copywriter PURPOSE < brief.md`. It takes one to three minutes, so run separate slots in parallel.
4. **Act on the exit code.**

| Exit | Meaning | Do |
|---|---|---|
| 0 | Passed | Deliver stdout unchanged |
| 1 | No draft passed | Read the reasons on stderr, fix the brief, run again |
| 2 | Usage or engine failure | Fix the command or `COPY_LLM` |
| 3 | Facts missing | Put the printed questions to the user |

Missing facts come from the user. A number, result, review or policy you supplied yourself is a false claim with their name on it.

If you edit passed copy by hand, run `copylint -p PURPOSE -b brief.md FILE` on it again.

## Reviewing existing copy

Run `copylint` on it, then judge it with `critic.md` in a fresh context that did not write it.

## No engine available

Follow `write.md`, run `copylint`, then have a fresh context apply `critic.md`. If you cannot get a fresh context, say the copy had no independent review.
