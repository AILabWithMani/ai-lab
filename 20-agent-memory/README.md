# 20 · AI Agent Memory Explained

Video: [*AI Agent Memory Explained: I Tested 4 Types on One Agent*](https://youtu.be/RWBtsSJKi2M) on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

An AI model keeps nothing between calls: every turn, your agent decides what to send back in. This folder is one small
agent on Claude Haiku 5.5 (through the Claude API, effort low) with four kinds of memory, each a Python class with two
methods (`context()` decides what is sent this turn, `forget()` sees each exchange that slides out of the window):

| Class | Memory | Kind of memory |
|---|---|---|
| `NoMemory` | the last 6 messages only | working |
| `Summary` | a running summary (≤ 120 words), rewritten by a second model call each time an exchange leaves the window | working, squeezed |
| `Vector` | every exchange that leaves the window is embedded (`BAAI/bge-small-en-v1.5`, CPU, via fastembed); the 3 closest come back | episodic |
| `Notes` | the agent saves facts with a `remember(key, value)` tool; every note is in the system prompt | semantic |
| `Full` | the reference: the whole conversation every turn | |

`chat.json` is the test: 42 messages, 10 made-up facts (Tom, Surf Hub, Postgres 16, Sarah on the backend, a Safari
login bug, Lisbon time, a $400 budget, a peanut allergy, a dog called Max, and a launch date that moves from March 14
to March 21) mixed into ordinary coding questions, then 10 questions asking for them back.

```sh
ant auth login                    # or set ANTHROPIC_API_KEY
uv run memory.py none             # one run of one memory type: none | summary | vector | notes | full [trial]
uv run memory.py score            # the scoreboard over every run in runs/
```

A fact counts as recalled when the answer contains it (word-start regex). "Took back" counts answers with
"correct my", "disregard" or "shouldn't have said/given". One run costs about $0.006 to $0.023.

## Results (DGX Spark, 2026-12-21, 5 runs each, `runs/`)

| Memory | Facts recalled /10 (per run) | Right answers taken back per run | Input tokens per turn | Cost per run |
|---|---|---|---|---|
| send everything | 10 (10 10 10 10 10) | 0 | 4,568 | $0.0232 |
| none | 0 (0 0 0 0 0) | 0.2 | 559 | $0.0059 |
| summary | 7.6 (9 7 7 7 8) | 0 | 1,670 | $0.0201 |
| vector | 10 (10 10 10 10 10) | 4.8 | 961 | $0.0084 |
| notes | 8.4 (8 9 9 8 8) | 0 | 1,282 | $0.0100 |

The changed launch date never came back as the old one (0 of 25 runs). The vector agent got every fact, then took
back right answers: it still sees its own earlier answers, but not the messages those facts came from, so it decides
it made them up. Keep the source message with each memory.

`runs-recorded/` holds the four runs shown in the video's terminal (recorded 2026-12-22, same code); they are extra
runs, not part of the averages above.
