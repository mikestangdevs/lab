# v2 difficulty calibration (DOES NOT COUNT)

**These runs are calibration only. They are not results, they will not be reported as results, and they are not part of any arm's score.** Their only job was to pick tasks that are hard enough to spread the arms out.

Setup: one attempt per task, DeepSeek V4.1 Flash (`DeepSeek-V4.1-Flash-1017` on the shared vLLM gateway) in OpenCode 1.19.6, inside the task image (`--cpus 2 --memory 6g`, fresh tmpfs HOME, network on for the gateway), 60-step cap, 30-min wall cap, same prompt the counted runs will get. At most 3 runs at once against the gateway. Graded by `scripts/v2common.py:grade` (restore target test paths, drop in hidden tests, no network). Pass = every FAIL_TO_PASS and every PASS_TO_PASS test passes.

Cost column = logged tokens x DeepSeek public list price for deepseek-flash at PEAK rates ($0.30/M input, $1.20/M output; read 2026-12-06). The gateway reports 0 cached tokens, so every input token is priced as a cache miss; the public API caches automatically, so real API cost would be lower. We paid $0 (internal gateway).

| task | pass | F2P failed | P2P failed | wall (s) | model calls | input tok | output tok | est. cost (USD, peak, no cache) | started (CT) |
|---|---|---|---|---|---|---|---|---|---|
| `babel-1299` | fail | 4/5 | 0/2461 | 140.6 | 31 | 985822 | 18760 | 0.318259 | 19:00 |
| `black-5455` | fail | 1/1 | 0/257 | 478.0 | 60 | 2981634 | 43771 | 0.947015 | 19:01 |
| `black-5533` | fail | 1/2 | 0/276 | 212.5 | 60 | 2852031 | 34699 | 0.897248 | 18:57 |
| `markdown-1648` | fail | 0/6 | 12/625 | 191.7 | 49 | 2135383 | 27517 | 0.673635 | 18:47 |
| `markdown-1696` | fail | 10/11 | 0/125 | 258.2 | 55 | 3045734 | 37788 | 0.959066 | 18:44 |
| `markdown-it-439` | fail | 1/5 | 0/322 | 122.2 | 25 | 889917 | 17415 | 0.287873 | 19:01 |
| `pydsettings-1006` | PASS | 0/42 | 0/355 | 203.1 | 60 | 4026592 | 35508 | 1.250587 | 19:04 |
| `pyjwt-1208` | fail | 5/9 | 0/61 | 169.4 | 40 | 1585573 | 22282 | 0.50241 | 18:51 |
| `pytest-15053` | fail | 19/19 | 0/233 | 442.1 | 60 | 2161493 | 33658 | 0.688837 | 18:52 |
| `sqlglot-9170` | fail | 5/5 | 0/159 | 189.5 | 50 | 2125243 | 18262 | 0.659487 | 18:49 |
| `sqlglot-9436` | fail | 3/3 | 0/218 | 233.0 | 58 | 2595984 | 25734 | 0.809676 | 18:53 |
| `tenacity-653` | PASS | 0/2 | 0/154 | 188.4 | 31 | 1096585 | 25232 | 0.359254 | 18:51 |
| `tinydb-658` | fail | 2/6 | 0/156 | 73.5 | 12 | 185924 | 2925 | 0.059287 | 18:43 |
| `tomlkit-716` | PASS | 0/1 | 0/447 | 135.4 | 34 | 1285066 | 19972 | 0.409486 | 18:45 |
| `tomlkit-717` | PASS | 0/1 | 0/450 | 122.4 | 36 | 1098446 | 14880 | 0.34739 | 18:43 |

All calibrated tasks: 4/15 passed.
Runs that used all 60 OpenCode steps (stopped by the step cap, not by choice): `black-5455`, `black-5533`, `pydsettings-1006`, `pytest-15053`. Worth deciding before the locked run whether 60 is the right cap for every harness.
Selected set (10 tasks): 4/10 passed in calibration.

## Superseded calibration runs

These ran on an earlier prompt that cut too much of the issue (it removed scope the hidden tests check). They were re-run on the final prompt; the old results are kept here for the record only.

- `markdown-it-439`: fail (F2P failed 3/5, P2P failed 2/322, 115.2 s)
- `pydsettings-1006`: fail (F2P failed 6/42, P2P failed 0/355, 196.1 s)

## Harness smoke tests (do not count)

One run per harness on a trivial 7-line bug (`smoke-task/`: `clamp()` returns swapped bounds; 3 tests), in `lab-v2-base:2026-12-07` with the same mounts and limits the counted runs will use. Purpose: prove each harness runs headless in the docker sandbox against the gateway and that its logs give tokens. Graded by running the 3 tests afterwards.

| arm | harness + model | exit | tests after | wall (s) | model calls | tool calls | input tok | output tok | est. cost (USD, peak, no cache) |
|---|---|---|---|---|---|---|---|---|---|
| ds-opencode | OpenCode 1.19.6 + DeepSeek V4.1 Flash (gateway, OpenAI API) | 0 | 3 passed in 0.01s | 5.6 | 6 | 6 | 45467 | 432 | 0.014158 |
| ds-claude | Claude Code 2.1.330 + DeepSeek V4.1 Flash (gateway /v1/messages, per-run env) | 0 | 3 passed in 0.01s | 3.4 | 5 | 4 | 61129 | 501 | 0.01894 |
| ds-hermes | Hermes Agent 0.21.7 (7cc3fb8) + DeepSeek V4.1 Flash (gateway, custom provider) | 0 | 3 passed in 0.00s | 18.6 | 6 | 5 | 58733 | 598 | 0.018337 |
| ds-freehand | FreeHand 0.1.3 (608160a9) + DeepSeek V4.1 Flash (gateway, --provider openai-chat) | 0 | 3 passed in 0.00s | 4.2 | 4 | 3 | 6277 | 540 | 0.002531 |
| opus-claude | Claude Code 2.1.330 + Claude Opus (user's plan; reference arm) | 0 | 3 passed in 0.01s | 9.3 | 4 | 3 | 7270 | 438 | 0.0811886 (Claude Code list-price estimate) |

## Harness notes for the counted run

Exact invocations are in `scripts/harness.py`. Every arm: image `lab-v2-task:<id>` (built on `lab-v2-base:2026-12-07`, `scripts/Dockerfile.base`), `--cpus 2 --memory 6g --pids-limit 1024`, fresh tmpfs HOME, workspace bind-mounted at /work, prompt mounted read-only, 60-step cap where the harness has one, 30-min wall cap via `timeout`. No global config of any tool is read or written.

- **OpenCode** 1.19.6 (host binary mounted read-only): `opencode run --format json -m labgw/DeepSeek-V4.1-Flash-1017 --auto`, config `configs/opencode.json` via `OPENCODE_CONFIG` (provider `labgw` -> gateway `/v1`, build agent steps 60, webfetch/websearch denied), models snapshot pinned, auto-update and model fetch off.
- **Claude Code** 2.1.330 on DeepSeek: per-run env only, as in the SOP 'Claude Code with DeepSeek' section 4: `ANTHROPIC_BASE_URL=http://10.20.10.19:8000`, placeholder `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_MODEL` and all `ANTHROPIC_DEFAULT_*_MODEL` + `CLAUDE_CODE_SUBAGENT_MODEL` = `deepseek-flash`; no credentials file mounted; `claude -p ... --output-format stream-json --verbose --max-turns 60 --disallowedTools WebFetch WebSearch --dangerously-skip-permissions`. Smoke log confirms every assistant message reports `model: deepseek-flash`. `~/.claude/settings.json` untouched.
- **Hermes** 0.21.7 at the same commit as the Spark install (7cc3fb8), installed in the image with `uv sync --frozen` on Python 3.14 (Hermes refuses wheel builds). Non-interactive works: `hermes -z PROMPT --usage-file /logs/hermes-usage.json --yolo -m DeepSeek-V4.1-Flash-1017 --provider custom --reasoning high`, with `HERMES_HOME` = a fresh dir under the run's logs (per-run `configs/hermes-config.yaml`; `~/.hermes` untouched). `--reasoning high` is required: Hermes' default `medium` makes the gateway return HTTP 400 (`reasoning_effort must be low, high, xhigh, max ...`). Caveat to record: OpenCode and Claude Code send their own defaults, so the effort level is not identical across arms.
- **FreeHand** 0.1.3 at microsoft/FreeHand 608160a9, installed in its own venv in the image (`/opt/freehand`; a host clone sits in `~/lab/tools/FreeHand`): `freehand --provider openai-chat --api-base http://10.20.10.19:8000/v1 --model DeepSeek-V4.1-Flash-1017 --api-key-env LABGW_KEY -p - --json`, prompt on stdin, `FREEHAND_HOME` under the run's logs. `models --sync` never run. FreeHand has no step cap of its own; only the 30-min wall cap applies.
- **Opus reference**: same Claude Code binary, `--model opus`, the user's credentials file mounted read-only. Grok Build is launched by the parent, 1 run per task.

### Measuring tokens, cost and time

- Wall time: monotonic clock around `docker run` in the runner, identical for every arm (includes container start and gateway queueing).
- Tokens/calls (`scripts/metrics.py`): OpenCode = sum of `step_finish.tokens` (input, output, reasoning, cache.read) in the JSON stream; Claude Code = final `result.usage` + `num_turns`, tool calls counted from `tool_use` blocks; Hermes = `--usage-file` JSON (incl. auxiliary title-generation call) + tool messages counted in `$HERMES_HOME/state.db`; FreeHand = final `result.usage` (`model_calls`, `tool_calls`, `input_tokens`, `cached_tokens`, `output_tokens`).
- Billable output: OpenCode reports reasoning separately, so output + reasoning; the others already include it.
- Dollars: the gateway is free to us, so 'cost' = logged tokens x DeepSeek public deepseek-flash list price, PEAK ($0.30/M in, $0.006/M cached in, $1.20/M out; off-peak is half). The gateway reports 0 cached tokens for every harness, so all input is priced uncached, an upper bound on what the public API (automatic prefix cache) would charge. Report it as 'would cost at list price', never as spend. Claude Code's own `total_cost_usd` on the DeepSeek arm uses Claude prices and must be ignored. Opus: Claude Code's `total_cost_usd` (list-price estimate; the plan itself is flat-rate).
- Cost per fixed bug = total est. cost of all runs in an arm / number of passing runs.

### Terminal recordings

Works headless. asciinema 2.4.0 is in `~/lab/.venv` (pip) and agg 1.9.0 (prebuilt aarch64 release binary) in `~/lab/tools/bin`; `scripts/record_demo.py` recorded OpenCode, FreeHand and Hermes on the smoke task (`data/recordings/*.cast` + `.gif`). No ffmpeg on the Spark, so MP4 needs an ffmpeg docker image. Limits: recording needs the harness's human output mode, which conflicts with the JSON streams we score from. OpenCode and FreeHand have a readable live view; Claude Code `-p` and Hermes `-z` print only the final answer. Options: (a) record separate, clearly labelled showcase runs in human mode, or (b) render a cast from the real JSON logs of counted runs (a replay, labelled as such).
- Contamination guard to add before the counted run: the sandbox has network (the harness needs the model API), so post-run, grep every transcript for `github.com`, `curl`, `wget`, `pip download`, `git clone` and flag any run that fetched upstream code.
