# AI Lab #23 / #24: tasks v2 (10 harder coding tasks for Claude Code)

Which quant of Qwen4-35B-A3B to run for local coding with Claude Code. The 10 "everyday" tasks of #21/#22 were
too easy (local model and Claude both 30/30), so these tasks work in a real project and are meant to split
strong from weak models.

## The project

`project/` is a vendored copy of **TinyDB** (https://github.com/msiemens/tinydb), commit
`378f4af53c4f02fa70228fc21e2658fc2ec7c2db` (2026-12-24), **MIT License** (`project/LICENSE`, source and commit
in `project/NOTICE`). Kept: `tinydb/` (9 modules, ~2,200 lines), `tests/` (8 files, ~2,500 lines, 261 tests),
LICENSE, README.rst; `pytest.ini` simplified (no coverage plugin), `.gitignore` added. Pure stdlib; the
tests need pytest and pyyaml, both in `.venv` (uv, Python 3.12). No network at test time.

**`project/` is unmodified upstream code.** The only planted bug lives in `setup/t05_trace.patch`, which
`run.py` applies to the run's copy before the agent starts:

- `setup/t05_trace.patch`: removes the `self._next_id = None` reset in `Table.insert_multiple`'s explicit-ID
  branch (so a later auto ID can collide with, or in a batch silently overwrite, a restored document) and adds
  the failing test `test_restore_backup_then_keep_inserting`. Not a bug in upstream TinyDB.

t03 (failed update leaves partial changes with MemoryStorage/CachingMiddleware) and t06 (one insert costs
O(table size)) are real behaviours of upstream TinyDB at this commit, not planted.

## The tasks (`tasks.json`, hidden tests in `hidden/`, reference fixes in `reference/`)

| id | kind | one line |
|---|---|---|
| t01_hooks | multi-file feature | `db.on/off('insert'/'update'/'remove', cb)`: callbacks with (table, ids) after each stored write |
| t02_gzip | multi-file feature | `GzipJSONStorage`, picked automatically for `*.gz` paths, works under CachingMiddleware, read-only mode |
| t03_atomic | bug seen only by running | a failed `update()` leaves half-applied changes with CachingMiddleware/MemoryStorage |
| t04_rename | refactor, 7 files | rename `Storage.read/write` to `load/save` everywhere incl. tests, no aliases |
| t05_trace | failing test, misleading trace | trace points at `insert()`; the bug is in `insert_multiple` (planted) |
| t06_perf | performance, timed | 30,000 single inserts must take under 3 s (untouched: about a minute) |
| t07_transaction | hard | `with db.transaction():` one write on commit, full rollback (IDs, caches, dropped tables), isolated per thread, other threads' writes wait |
| t08_multiproc | hard | several processes on one JSON file: no lost writes, unique IDs, no stale cache, SIGKILL mid-save never corrupts the file |
| t09_cli | judgement | read-only `python -m tinydb FILE tables/count/dump/find` with JSON values, exit code 2 on errors |
| t10_index | hard, timed | `create_index(field)`: equality lookups (also inside `&`) skip the scan; 2,000 lookups on 200k docs < 1.5 s, insert+lookup rounds on 100k docs fast; always equal to a scan |

`retired/` keeps the first-round t10_paging (sorting and paging) task, dropped because it was too easy.

Hidden tests check behaviour, not wording. `verify.py` checks for every task that the hidden test fails on the
untouched project (after the setup patch), passes with `reference/<id>.patch`, and that the project's own
suite still passes with the patch: **10/10 OK**. Tests t04-t08 also run the project's suite themselves.

## Running

    ./serve.sh q4                                # llama-server :8092, thinking off, -c 65536 (q2|q3|q4|q8)
    .venv/bin/python run.py one q4 t07_transaction 1
    .venv/bin/python run.py all claude 1
    .venv/bin/python run.py score

    ./arm.sh q4 1                                # all of it for one quant: stops vllm-qwen38, serves, runs
                                                 # every task, then always stops llama-server and restarts vllm-qwen38

By hand: stop `vllm-qwen38` before serving a local model and `docker start vllm-qwen38` afterwards.
Run repos live in `/tmp/ailab23-*` (outside this folder, so the agent can't read hidden/ or reference/) and
are deleted after each run; `runs/<arm>/<task>-<trial>/` keeps transcript.jsonl, diff.patch, test.txt,
tools.json (steps, tool calls, every tool error) and result.json. Limits: 30 min per run for claude, 60 min for
the local arms.

## Calibration (1 trial each)

Run 2026-12-25 on the DGX Spark, Claude Code 2.1.302, one trial per task. Minutes are wall time per run.

| task | claude (claude-opus-5-5) | min | q4 (UD-Q4_K_XL, thinking off) | min | q4 turns / tool errors |
|---|---|---|---|---|---|
| t01_hooks | pass | 1.1 | pass | 13.2 | 52 / 3 |
| t02_gzip | pass | 0.8 | pass | 14.3 | 34 / 0 |
| t03_atomic | pass | 1.0 | **fail** (shallow copy: nested-mutation cases) | 9.2 | 41 / 1 |
| t04_rename | pass | 0.5 | pass | 8.9 | 62 / 0 |
| t05_trace | pass | 0.3 | pass | 2.3 | 10 / 0 |
| t06_perf | pass | 2.5 | pass | 34.1 | 104 / 3 |
| t07_transaction | pass | 5.7 | **fail** (thread isolation) | 17.4 | 41 / 1 |
| t08_multiproc | pass | 8.7 | **fail** (lost writes, IDs, stale cache, corrupt on kill) | 12.4 | 29 / 0 |
| t09_cli | pass | 1.1 | pass | 5.2 | 40 / 0 |
| t10_index | pass | 4.5 | **fail** (Claude Code stopped: "Autocompact is thrashing" in the 64K context, no code written) | 7.6 | 19 / 0 |
| **total** | **10/10** | 2.6 avg, 26 total | **6/10** | 12.5 avg, 125 total | |

Claude scored 10/10 even after one round of hardening (the first-round t07 and t08 and the retired
t10_paging were all solved in 0.8-3.3 min; t07 got thread isolation, t08 got crash safety, and the index task
replaced paging). The brief's target was 7-9 for Claude, so it was not met. q4 sits in the middle (6/10), so
there is room above and below it for the other quants. Claude's run is in `runs/claude/`; the first-round runs
of the replaced tasks are in `runs-retired/claude/`.

