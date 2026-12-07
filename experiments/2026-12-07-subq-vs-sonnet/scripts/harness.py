"""Docker command builders for the two arms. Both: same task image, same mounts, same limits (2 CPU / 6 GB / 1024 pids),
fresh tmpfs HOME, per-run config only, same PROMPT.md bytes, same 30-min wall cap, 100 steps / 100 max-turns.
  subq   : OpenCode 1.19.6, model opencode/subq-savant-1.4-free (free, served by OpenCode), network labsv-oc-int -> labsv-egress-oc
  sonnet : Claude Code 2.1.330 (Michael's paid plan via his OAuth credentials, mounted read-only; no base-URL override),
           model pinned to the id Claude Code reported for `--model sonnet` in the smoke test, network labsv-cc-int -> labsv-egress-cc
Web tools are denied in both (OpenCode permission webfetch/websearch=deny; Claude Code --disallowedTools WebFetch WebSearch)."""
import os, pathlib
HOME = pathlib.Path.home()
EXP = pathlib.Path(__file__).resolve().parent.parent
CFG = EXP / "configs"
OPENCODE_BIN = str(HOME / ".opencode/bin/opencode")
CLAUDE_BIN = str(HOME / ".local/share/claude/versions/2.1.330")
CLAUDE_CRED = str(HOME / ".claude/.credentials.json")
MAX_STEPS = 100
UID, GID = os.getuid(), os.getgid()
SONNET_ID = os.environ.get("LAB_SONNET_ID", (CFG / "sonnet-model-id.txt").read_text().strip() if (CFG / "sonnet-model-id.txt").exists() else "sonnet")
MODELS = {"subq": "opencode/subq-savant-1.4-free", "sonnet": SONNET_ID}
HARNESS = {"subq": "opencode", "sonnet": "claude"}

def docker_cmd(arm, name, work, logs, image, prompt_file, wall):
    net = "oc" if arm == "subq" else "cc"
    proxy = f"http://labsv-egress-{net}:3128"
    c = ["docker", "run", "--rm", "--name", name, "--user", f"{UID}:{GID}",
         "--network", f"labsv-{net}-int", "--cpus", "2", "--memory", "6g", "--pids-limit", "1024",
         "-e", "HOME=/home/agent", "--mount", "type=tmpfs,destination=/home/agent,tmpfs-mode=1777",
         "-v", f"{work}:/work", "-w", "/work", "-v", f"{logs}:/logs",
         "-v", f"{prompt_file}:/task/PROMPT.md:ro", "-v", f"{CFG}:/cfg:ro",
         "-e", f"HTTPS_PROXY={proxy}", "-e", f"https_proxy={proxy}"]
    t = ["timeout", "-k", "15", str(wall)]
    if arm == "subq":
        c += ["-v", f"{OPENCODE_BIN}:/usr/local/bin/opencode:ro",
              "-e", "OPENCODE_CONFIG=/cfg/opencode.json",
              "-e", "OPENCODE_MODELS_PATH=/cfg/models-snapshot-2026-12-07.json",
              "-e", "OPENCODE_DISABLE_MODELS_FETCH=1", "-e", "OPENCODE_DISABLE_AUTOUPDATE=1",
              image] + t + ["sh", "-c", f'exec opencode run --format json --title {name} -m {MODELS[arm]} --auto "$(cat /task/PROMPT.md)"']
    else:
        c += ["-v", f"{CLAUDE_BIN}:/usr/local/bin/claude:ro",
              "-e", "DISABLE_AUTOUPDATER=1", "-e", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1",
              "-v", f"{CLAUDE_CRED}:/home/agent/.claude/.credentials.json:ro",
              image] + t + ["sh", "-c", 'exec claude -p "$(cat /task/PROMPT.md)" --model ' + MODELS[arm] +
              f' --output-format stream-json --verbose --max-turns {MAX_STEPS}'
              ' --disallowedTools WebFetch WebSearch --dangerously-skip-permissions']
    return c
