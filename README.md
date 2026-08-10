# sssf-demo

**A working, Windows-ported deployment of IndyDevDan's Super Simple Software Factory — with three demonstrated examples where AI agent workflows planned, built, tested, and committed a real Python CLI.**

📄 **Live demo report: [az9713.github.io/sssf-demo](https://az9713.github.io/sssf-demo/)**

[![Demo report screenshot](docs/screenshot.jpg)](https://az9713.github.io/sssf-demo/)

📘 **New to agents and factories? Read the walkthrough: [How SSSF works, explained from zero](https://az9713.github.io/sssf-demo/how-sssf-works.html)**

[![How SSSF works screenshot](docs/screenshot-how-sssf-works.png)](https://az9713.github.io/sssf-demo/how-sssf-works.html)

## What this is

[IndyDevDan](https://www.youtube.com/@indydevdan) published a video called **"Super Simple Software Factory"** and the companion repo [disler/super-simple-software-factory](https://github.com/disler/super-simple-software-factory). The idea: *agents plus code*. Deterministic Python scripts — **ADWs** (AI Developer Workflows) — own sequencing, retries, and acceptance. Coding agents (the [pi coding agent](https://github.com/badlogic/pi-mono)) work inside bounded phases. Typed JSON envelopes carry context between phases, gates validate every claim, and every event streams into a SQLite trace. **Agent proposes, code disposes.**

This repo is that factory, stamped into a target repo and actually run — on Windows 11 under Git Bash, which required five patches to the factory's templates (see the report). The factory then built the demo app in this repo by itself.

## What the factory built (not me, not by hand)

`spendlog` — a CLI expense tracker under `src/spendlog/` with 16 pytest tests:

```
uv run python -m spendlog add --date 2026-08-08 --amount 12.50 --category food --note lunch
uv run python -m spendlog list --month 2026-08
uv run python -m spendlog budget set --category food --amount 100
uv run python -m spendlog report --month 2026-08     # prints: food: 150.00 / 100.00 OVER
```

- Commit `16ebb96` (CLI + 8 tests) was made by the ADW chain itself after its test phase went green.
- Commit `d035b68` is the planner's spec, committed *before* any code existed to blur it.
- The budgets feature was built and test-verified by run `8d26a508`; its review phase died when the API account ran out of credits mid-run — the [report](https://az9713.github.io/sssf-demo/) tells that story as demo content (honest failure + session-joined recovery).

## The three examples

| # | Command | What it showcases |
|---|---|---|
| 1 | `just demo` | The whole spine: config → session → pi subprocess → typed envelope → gate → SQLite trace |
| 2 | `just sdlc requests/spendlog-cli.md` | plan → build → **test as code, not agent** → commit-only-after-green |
| 3 | `just simple-sdlc requests/spendlog-budgets.md` | Full chain, spec-first commit, diff-vs-claims gate, bounded retries, honest failure, `--adw-id` session joining |

## Run it yourself

1. Install: `uv`, `node` + `pi` (`npm i -g @earendil-works/pi-coding-agent`), `sqlite3`, `just`, and Python 3.13+.
2. Put a funded provider key in `.env` (copy `.env.sample`) and point the roster at it in `adws/adw_sssf_config/sssf.config.yaml` (`model: provider/model-id`).
3. `just demo` — two cheap read-only runs prove the path.
4. `just sessions` / `just phases <adw_id>` — read the trace. `just obs` boots the visualizer (needs bun).

> Note: the roster in this repo is parked on groq's free tier, which is too small for agent prompts (8k TPM). Swap in a funded provider before running.

## Credits

- **IndyDevDan** — the Super Simple Software Factory concept, [video](https://www.youtube.com/@indydevdan) and [upstream repo](https://github.com/disler/super-simple-software-factory).
- **Mario Zechner** — the [pi coding agent](https://github.com/badlogic/pi-mono).
- Windows port + demo runs: this repo (see [WINDOWS-CHANGES in the report](https://az9713.github.io/sssf-demo/)).
