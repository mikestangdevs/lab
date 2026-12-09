"""Docker command builder for the clone race. Both arms: same base image lab-v2-base:2026-12-07, same mounts, same limits
(2 CPU / 6 GB / 1024 pids), fresh tmpfs HOME, per-run config only, network labfg-int (--internal) whose only exit is
labcr-egress, 100-step cap, 30-min wall cap. Ember arm = the muse-ember real-bugs harness (OpenCode 1.19.6, free hosted
endpoint, pinned models snapshot, --auto). Opus arm = the hard shootout's opus-claude arm (Claude Code 2.1.330, -p,
stream-json, --max-turns 100, WebFetch/WebSearch disallowed, credentials mounted read-only)."""
import os, pathlib
HOME = pathlib.Path.home()
EXP = pathlib.Path(__file__).resolve().parent.parent
CFG = EXP / "configs"
OPENCODE_BIN = str(HOME / ".opencode/bin/opencode")
CLAUDE_BIN = str(HOME / ".local/share/claude/versions/2.1.330")
CLAUDE_CRED = str(HOME / ".claude/.credentials.json")
IMAGE = "lab-v2-base:2026-12-07"
NET = "labfg-int"
PROXY = "http://labcr-egress:3128"
MAX_STEPS = 100
UID, GID = os.getuid(), os.getgid()
OUTPUT_CAP = os.environ.get("CR_OUTPUT_TOKEN_MAX")   # round 2: raises OpenCode's per-response output cap (ember arm only); unset = round-1 default (32000)
ARMS = {"ember": "opencode/muse-ember-1.1-free", "opus": "opus"}

def docker_cmd(arm, name, work, logs, prompt_file, wall):
    c = ["docker", "run", "--rm", "--name", name, "--user", f"{UID}:{GID}",
         "--network", NET, "--cpus", "2", "--memory", "6g", "--pids-limit", "1024",
         "-e", "HOME=/home/agent", "--mount", "type=tmpfs,destination=/home/agent,tmpfs-mode=1777",
         "-v", f"{work}:/work", "-w", "/work", "-v", f"{logs}:/logs",
         "-v", f"{prompt_file}:/task/PROMPT.md:ro", "-v", f"{CFG}:/cfg:ro",
         "-e", f"HTTPS_PROXY={PROXY}", "-e", f"https_proxy={PROXY}"]
    t = ["timeout", "-k", "15", str(wall)]
    if arm == "ember":
        c += ["-v", f"{OPENCODE_BIN}:/usr/local/bin/opencode:ro",
              "-e", "OPENCODE_CONFIG=/cfg/opencode.json",
              "-e", "OPENCODE_MODELS_PATH=/cfg/models-snapshot-2026-12-09.json",
              "-e", "OPENCODE_DISABLE_MODELS_FETCH=1", "-e", "OPENCODE_DISABLE_AUTOUPDATE=1"]
        if OUTPUT_CAP: c += ["-e", f"OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX={OUTPUT_CAP}"]
        c += [IMAGE] + t + ["sh", "-c", f'exec opencode run --format json --title {name} -m {ARMS[arm]} --auto "$(cat /task/PROMPT.md)"']
    else:
        c += ["-v", f"{CLAUDE_BIN}:/usr/local/bin/claude:ro",
              "-e", "DISABLE_AUTOUPDATER=1", "-e", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1",
              "-v", f"{CLAUDE_CRED}:/home/agent/.claude/.credentials.json:ro",
              IMAGE] + t + ["sh", "-c", 'exec claude -p "$(cat /task/PROMPT.md)" --model opus'
              f' --output-format stream-json --verbose --max-turns {MAX_STEPS}'
              ' --disallowedTools WebFetch WebSearch --dangerously-skip-permissions']
    return c
