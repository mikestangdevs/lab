"""Generate candidates.md and calibration.md from task meta, calibration results and timing."""
import json, pathlib, sys, statistics
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from task_specs import SPECS
from mktask import V2, EXP
from metrics import collect
from mkprompt import EDITS
picked = {(x["repo"], x["pr"]): x for x in json.loads((pathlib.Path(__file__).parent / "picked.json").read_text())}
timing = json.loads((V2 / "setup_timing.json").read_text()) if (V2 / "setup_timing.json").exists() else {}
DEC = json.loads((pathlib.Path(__file__).parent / "decisions.json").read_text())

def sh_lines(patch):
    add = sum(1 for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++"))
    rem = sum(1 for l in patch.splitlines() if l.startswith("-") and not l.startswith("---"))
    return add, rem

rows, cal = [], []
for s in SPECS:
    tid = s["id"]; d = EXP / "tasks" / tid
    m = json.loads((d / "meta.json").read_text()) if (d / "meta.json").exists() else None
    pk = picked[(s["repo"], s["pr"])]
    gold = (d / "gold.patch").read_text() if (d / "gold.patch").exists() else ""
    code_files = [f for f in (m["src"] if m else []) if f.endswith(".py")]
    a, r = sh_lines(gold)
    rows.append(dict(id=tid, repo=s["repo"], pr=s["pr"], pr_url=f"https://github.com/{s['repo']}/pull/{s['pr']}",
                     issue_url=f"https://github.com/{s['repo']}/issues/{s['issue']}", merged=pk["merged"][:10],
                     merge=m["merge"] if m else s["merge"], base=m["base"] if m else "", code_files=code_files,
                     gold_add=a, gold_rem=r, hidden=m["hidden"] if m else s["tests"],
                     f2p=len(m["validation"]["f2p"]) if m else 0, p2p=len(m["validation"]["p2p"]) if m else 0,
                     valid=m["valid"] if m else False, val_secs=sum(x["secs"] for x in m["validation"]["runs"]) if m else None,
                     timing=timing.get(tid), decision=DEC[tid]))
    rd = V2 / "calibration/ds-opencode" / tid
    if (rd / "result.json").exists():
        res = json.loads((rd / "result.json").read_text())
        met = collect("ds-opencode", rd / "logs")
        cal.append(dict(res=res, met=met))

L = ["# v2 hard shootout: candidate tasks (DRAFT, not locked)", "",
     "Mined 2026-12-06 from merged upstream bug-fix PRs. Nothing here has been run by a counted arm.", "",
     "## How they were found", "",
     "- `scripts/mine.py` pulled merged PRs (GitHub GraphQL) from 62 popular pure-Python repos and kept ones merged on/after 2026-07-01 that change both source and tests and have a bug-ish title/label: 1,264 hits (`data/mined_prs.json.gz`).",
     "- Hand-picked 16 with a linked issue, a real root cause (not a one-liner typo), 1-4 source files, and a repo that installs with plain pip. All 16 were merged 2026-07-12 .. 2026-12-03, after SWE-bench and its variants were built, so none is a SWE-bench instance.",
     "- `scripts/mktask.py` per task: blobless clone, base = first parent of the upstream merge commit, upstream diff split into **gold** (source; kept for validation only, never shown) and **hidden** (every changed file under a tests dir, post-fix version). Per-task image `lab-v2-task:<id>` = `lab-v2-base:2026-12-07` + repo at base + `pip install`. The agent workspace is that `/work` tree with a fresh one-commit git repo, so the upstream history (and the fix) is not in `.git`.",
     "- Validation, all inside the task image with `--network none`: hidden tests on the pre-fix tree (A, twice) and on pre-fix + gold (B, twice). FAIL_TO_PASS = fails in both A runs and passes in both B runs; PASS_TO_PASS = passes in all four. Valid = at least one FAIL_TO_PASS, nothing that passes before breaks with gold, nothing flaky.",
     "- Prompt = fixed preamble + issue title + issue body verbatim, minus pointers to the fix itself (edits listed below).", "",
     "## Candidates", "",
     "| task | upstream PR | issue | merged | code files (gold +/-) | hidden F2P / P2P | valid | setup (clone + no-cache build + 1 test run) | status |",
     "|---|---|---|---|---|---|---|---|---|"]
for x in rows:
    t = x["timing"]
    ts = f'{t["total_s"]} s ({t["clone_s"]} + {t["image_build_nocache_s"]} + {t["hidden_test_run_s"]})' if t else "not measured"
    L.append(f'| `{x["id"]}` | [{x["repo"]}#{x["pr"]}]({x["pr_url"]}) | [issue]({x["issue_url"]}) | {x["merged"]} | {len(x["code_files"])} (+{x["gold_add"]}/-{x["gold_rem"]}) | {x["f2p"]} / {x["p2p"]} | {"yes" if x["valid"] else "**no**"} | {ts} | {x["decision"]["status"]} |')
L += ["", "Upstream commits (base = what the agent gets, merge = upstream fix):", ""]
for x in rows:
    L.append(f'- `{x["id"]}`: base `{x["base"][:12]}`, merge `{x["merge"][:12]}`; gold touches {", ".join("`"+f+"`" for f in x["code_files"])}; hidden: {", ".join("`"+f+"`" for f in x["hidden"])}')
L += ["", "## Decisions and notes", ""]
for x in rows:
    L.append(f'- `{x["id"]}` ({x["decision"]["status"]}): {x["decision"]["why"]}')
L += ["", "## Prompt edits (everything else is the reporter's text, verbatim)", ""]
for tid, eds in EDITS.items():
    for kind, a, b in eds:
        L.append(f'- `{tid}`: {kind} `{a[:110]}{"..." if len(a) > 110 else ""}`' + (f' -> `{b}`' if b else " -> removed"))
(EXP / "candidates.md").write_text("\n".join(L) + "\n")

C = ["# v2 difficulty calibration (DOES NOT COUNT)", "",
     "**These runs are calibration only. They are not results, they will not be reported as results, and they are not part of any arm's score.** Their only job was to pick tasks that are hard enough to spread the arms out.", "",
     "Setup: one attempt per task, DeepSeek V4.1 Flash (`DeepSeek-V4.1-Flash-1017` on the shared vLLM gateway) in OpenCode 1.19.6, inside the task image (`--cpus 2 --memory 6g`, fresh tmpfs HOME, network on for the gateway), 60-step cap, 30-min wall cap, same prompt the counted runs will get. At most 3 runs at once against the gateway. Graded by `scripts/v2common.py:grade` (restore target test paths, drop in hidden tests, no network). Pass = every FAIL_TO_PASS and every PASS_TO_PASS test passes.", "",
     "Cost column = logged tokens x DeepSeek public list price for deepseek-flash at PEAK rates ($0.30/M input, $1.20/M output; read 2026-12-06). The gateway reports 0 cached tokens, so every input token is priced as a cache miss; the public API caches automatically, so real API cost would be lower. We paid $0 (internal gateway).", "",
     "| task | pass | F2P failed | P2P failed | wall (s) | model calls | input tok | output tok | est. cost (USD, peak, no cache) | started (CT) |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for c in sorted(cal, key=lambda c: c["res"]["task"]):
    r, m = c["res"], c["met"]
    C.append(f'| `{r["task"]}` | {"PASS" if r["passed"] else "fail"} | {len(r["f2p_failed"])}/{r["f2p_total"]} | {len(r["p2p_failed"])}/{r["p2p_total"]} | {r["wall_s"]} | {m["calls"]} | {m["input"]} | {m["billable_output"]} | {m["est_cost_usd_peak"]} | {r["start_ct"][11:16]} |')
npass = sum(c["res"]["passed"] for c in cal)
capped = [c["res"]["task"] for c in cal if c["met"]["calls"] >= 60]
C += ["", f"All calibrated tasks: {npass}/{len(cal)} passed.",
      f"Runs that used all 60 OpenCode steps (stopped by the step cap, not by choice): {', '.join('`'+t+'`' for t in sorted(capped))}. Worth deciding before the locked run whether 60 is the right cap for every harness."]
sel = [x["id"] for x in rows if x["decision"]["status"].startswith("selected")]
cs = [c for c in cal if c["res"]["task"] in sel]
C += [f"Selected set ({len(sel)} tasks): {sum(c['res']['passed'] for c in cs)}/{len(cs)} passed in calibration.", ""]
sup = V2 / "calibration/superseded-prompt-v1"
if sup.exists():
    C += ["## Superseded calibration runs", "", "These ran on an earlier prompt that cut too much of the issue (it removed scope the hidden tests check). They were re-run on the final prompt; the old results are kept here for the record only.", ""]
    for rd in sorted(sup.iterdir()):
        if (rd / "result.json").exists():
            r = json.loads((rd / "result.json").read_text())
            C.append(f'- `{r["task"]}`: {"PASS" if r["passed"] else "fail"} (F2P failed {len(r["f2p_failed"])}/{r["f2p_total"]}, P2P failed {len(r["p2p_failed"])}/{r["p2p_total"]}, {r["wall_s"]} s)')
SM = V2 / "smoke"
C += ["", "## Harness smoke tests (do not count)", "",
      "One run per harness on a trivial 7-line bug (`smoke-task/`: `clamp()` returns swapped bounds; 3 tests), in `lab-v2-base:2026-12-07` with the same mounts and limits the counted runs will use. Purpose: prove each harness runs headless in the docker sandbox against the gateway and that its logs give tokens. Graded by running the 3 tests afterwards.", "",
      "| arm | harness + model | exit | tests after | wall (s) | model calls | tool calls | input tok | output tok | est. cost (USD, peak, no cache) |",
      "|---|---|---|---|---|---|---|---|---|---|"]
NAMES = {"ds-opencode": "OpenCode 1.19.6 + DeepSeek V4.1 Flash (gateway, OpenAI API)",
         "ds-claude": "Claude Code 2.1.330 + DeepSeek V4.1 Flash (gateway /v1/messages, per-run env)",
         "ds-hermes": "Hermes Agent 0.21.7 (7cc3fb8) + DeepSeek V4.1 Flash (gateway, custom provider)",
         "ds-freehand": "FreeHand 0.1.3 (608160a9) + DeepSeek V4.1 Flash (gateway, --provider openai-chat)",
         "opus-claude": "Claude Code 2.1.330 + Claude Opus (user's plan; reference arm)"}
for arm in ["ds-opencode", "ds-claude", "ds-hermes", "ds-freehand", "opus-claude"]:
    sj = SM / arm / "smoke.json"
    if not sj.exists(): continue
    r = json.loads(sj.read_text()); m = collect(arm, SM / arm / "logs")
    cost = m["est_cost_usd_peak"] if arm.startswith("ds-") else f'{m.get("claude_cost_usd")} (Claude Code list-price estimate)'
    C.append(f'| {arm} | {NAMES[arm]} | {r["rc"]} | {r["pytest"].splitlines()[-1]} | {r["wall_s"]} | {m["calls"]} | {m["tool_calls"]} | {m["input"]} | {m["billable_output"]} | {cost} |')

C += ["", "## Harness notes for the counted run", "",
 "Exact invocations are in `scripts/harness.py`. Every arm: image `lab-v2-task:<id>` (built on `lab-v2-base:2026-12-07`, `scripts/Dockerfile.base`), `--cpus 2 --memory 6g --pids-limit 1024`, fresh tmpfs HOME, workspace bind-mounted at /work, prompt mounted read-only, 60-step cap where the harness has one, 30-min wall cap via `timeout`. No global config of any tool is read or written.", "",
 "- **OpenCode** 1.19.6 (host binary mounted read-only): `opencode run --format json -m labgw/DeepSeek-V4.1-Flash-1017 --auto`, config `configs/opencode.json` via `OPENCODE_CONFIG` (provider `labgw` -> gateway `/v1`, build agent steps 60, webfetch/websearch denied), models snapshot pinned, auto-update and model fetch off.",
 "- **Claude Code** 2.1.330 on DeepSeek: per-run env only, as in the SOP 'Claude Code with DeepSeek' section 4: `ANTHROPIC_BASE_URL=http://10.20.10.19:8000`, placeholder `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_MODEL` and all `ANTHROPIC_DEFAULT_*_MODEL` + `CLAUDE_CODE_SUBAGENT_MODEL` = `deepseek-flash`; no credentials file mounted; `claude -p ... --output-format stream-json --verbose --max-turns 60 --disallowedTools WebFetch WebSearch --dangerously-skip-permissions`. Smoke log confirms every assistant message reports `model: deepseek-flash`. `~/.claude/settings.json` untouched.",
 "- **Hermes** 0.21.7 at the same commit as the Spark install (7cc3fb8), installed in the image with `uv sync --frozen` on Python 3.14 (Hermes refuses wheel builds). Non-interactive works: `hermes -z PROMPT --usage-file /logs/hermes-usage.json --yolo -m DeepSeek-V4.1-Flash-1017 --provider custom --reasoning high`, with `HERMES_HOME` = a fresh dir under the run's logs (per-run `configs/hermes-config.yaml`; `~/.hermes` untouched). `--reasoning high` is required: Hermes' default `medium` makes the gateway return HTTP 400 (`reasoning_effort must be low, high, xhigh, max ...`). Caveat to record: OpenCode and Claude Code send their own defaults, so the effort level is not identical across arms.",
 "- **FreeHand** 0.1.3 at microsoft/FreeHand 608160a9, installed in its own venv in the image (`/opt/freehand`; a host clone sits in `~/lab/tools/FreeHand`): `freehand --provider openai-chat --api-base http://10.20.10.19:8000/v1 --model DeepSeek-V4.1-Flash-1017 --api-key-env LABGW_KEY -p - --json`, prompt on stdin, `FREEHAND_HOME` under the run's logs. `models --sync` never run. FreeHand has no step cap of its own; only the 30-min wall cap applies.",
 "- **Opus reference**: same Claude Code binary, `--model opus`, the user's credentials file mounted read-only. Grok Build is launched by the parent, 1 run per task.", "",
 "### Measuring tokens, cost and time", "",
 "- Wall time: monotonic clock around `docker run` in the runner, identical for every arm (includes container start and gateway queueing).",
 "- Tokens/calls (`scripts/metrics.py`): OpenCode = sum of `step_finish.tokens` (input, output, reasoning, cache.read) in the JSON stream; Claude Code = final `result.usage` + `num_turns`, tool calls counted from `tool_use` blocks; Hermes = `--usage-file` JSON (incl. auxiliary title-generation call) + tool messages counted in `$HERMES_HOME/state.db`; FreeHand = final `result.usage` (`model_calls`, `tool_calls`, `input_tokens`, `cached_tokens`, `output_tokens`).",
 "- Billable output: OpenCode reports reasoning separately, so output + reasoning; the others already include it.",
 "- Dollars: the gateway is free to us, so 'cost' = logged tokens x DeepSeek public deepseek-flash list price, PEAK ($0.30/M in, $0.006/M cached in, $1.20/M out; off-peak is half). The gateway reports 0 cached tokens for every harness, so all input is priced uncached, an upper bound on what the public API (automatic prefix cache) would charge. Report it as 'would cost at list price', never as spend. Claude Code's own `total_cost_usd` on the DeepSeek arm uses Claude prices and must be ignored. Opus: Claude Code's `total_cost_usd` (list-price estimate; the plan itself is flat-rate).",
 "- Cost per fixed bug = total est. cost of all runs in an arm / number of passing runs.", "",
 "### Terminal recordings", "",
 "Works headless. asciinema 2.4.0 is in `~/lab/.venv` (pip) and agg 1.9.0 (prebuilt aarch64 release binary) in `~/lab/tools/bin`; `scripts/record_demo.py` recorded OpenCode, FreeHand and Hermes on the smoke task (`data/recordings/*.cast` + `.gif`). No ffmpeg on the Spark, so MP4 needs an ffmpeg docker image. Limits: recording needs the harness's human output mode, which conflicts with the JSON streams we score from. OpenCode and FreeHand have a readable live view; Claude Code `-p` and Hermes `-z` print only the final answer. Options: (a) record separate, clearly labelled showcase runs in human mode, or (b) render a cast from the real JSON logs of counted runs (a replay, labelled as such).",
 "- Contamination guard to add before the counted run: the sandbox has network (the harness needs the model API), so post-run, grep every transcript for `github.com`, `curl`, `wget`, `pip download`, `git clone` and flag any run that fetched upstream code."]

(EXP / "calibration.md").write_text("\n".join(C) + "\n")
print("ok", len(rows), len(cal))
