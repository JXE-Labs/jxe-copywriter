# jxe-copywriter

A copywriter that works like a UNIX filter: brief in, copy out.

```bash
uv run ./copywriter headline < brief.example.md > headline.txt
uv run ./copywriter -l                           # the 25 purposes
uv run ./copylint -p headline -b brief.example.md headline.txt
pbpaste | uv run ./copylint                      # check any text
```

## What goes in

| Section | Holds | |
|---|---|---|
| Awareness | What the reader already knows, which decides how the copy opens | optional |
| Reader, Action, Facts, Voice | Who it is for, what they should do, what is true, how it sounds | required |
| Customer words | Real quotes from reviews, messages or calls. The most useful thing you can add | optional |
| Heard before | What rivals already promise this reader | optional |
| Raw copy | A draft to rewrite | optional |
| Samples | Writing whose voice to match | optional |
| Constraints | `max chars: 60`, `min words: 20`, `must include: free returns`, or any rule in words | optional |
| Product, Banned, Context | What it is, phrases never to use, what surrounds the copy | optional |

`brief.example.md` shows all of them. Limits you set are binding. The sizes in `purposes.tsv` are only a guide.

## What happens

It drafts, checks the draft with code, then has a second model call that did not write it look for reasons to reject it. Findings come in two kinds:

- `BLOCK`: untrue, banned, breaks a constraint, or broken output. It must be fixed, or no copy comes out.
- `EDIT`: it could persuade better. It gets one revision, then the copy ships with the remaining advice on stderr.

If the brief lacks facts, you get questions.

Needs `uv` (Python 3 + `textstat`) and one LLM command line. No extra API key.

## What it does and does not guarantee

Checked by code on every run: no number that is missing from the brief, no banned phrase, no broken limit or missing phrase from your constraints, Grade 7 or below on both Flesch-Kincaid and ARI (`textstat`), and no output without a reviewer's PASS. Machine-writing patterns in `tells.tsv` are flagged and get one revision.

Judged by a model, so strong but not certain: unsupported claims in words, voice, clarity, whether it sounds human. A person should read claims about health, safety, money or law before they go live. The critic checks copy against the brief; it cannot know whether the brief is true.

## Engine

`COPY_LLM` is any command that reads a prompt on stdin and prints the reply. The default is `claude -p` with your settings, tools and memory switched off:

```bash
export COPY_LLM='claude -p --model sonnet --safe-mode --tools "" --no-session-persistence'
```

OpenCode, with an empty config directory so your global rules stay out:

```bash
export COPY_LLM="env XDG_CONFIG_HOME=$(mktemp -d) OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1 OPENCODE_DISABLE_EXTERNAL_SKILLS=1 opencode run --standalone --archived"
```

The engine must not load personal instructions. A global "be terse" rule ends up in the copy.

## Use as a skill or subagent

Link the repo as a skill, and the agent file if you want a subagent:

| Tool | Skill | Subagent |
|---|---|---|
| Claude Code | `ln -s "$PWD" ~/.claude/skills/jxe-copywriter` | `ln -s "$PWD/agents/copywriter.md" ~/.claude/agents/` |
| OpenCode | `ln -s "$PWD" ~/.config/opencode/skills/jxe-copywriter` | `ln -s "$PWD/agents/copywriter.md" ~/.config/opencode/agents/` |

Any other agent that reads `AGENTS.md` is pointed to `SKILL.md`.

## Files

| File | Holds |
|---|---|
| `purposes.tsv` | The job and usual size of each kind of copy |
| `tells.tsv` | Patterns that mark machine or lazy writing |
| `principles.md` | What good copy does, shared by writer and reviewer |
| `write.md`, `critic.md` | Prompts for the writer and the reviewer |
| `SOURCES.md` | Which book each rule came from, and how conflicts were settled |

Tests: `uv run python3 test_copy.py`
