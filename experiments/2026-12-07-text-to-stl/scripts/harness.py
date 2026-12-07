"""Docker command builders for the 3 arms. All: image lab-cad:2026-12-07, 2 CPU / 6 GB / 1024 pids, fresh tmpfs HOME,
per-run config only, identical PROMPT.md bytes, 20-min wall (timeout -k 15), 100 steps / --max-turns 100, web tools off.
  sonnet   : Claude Code 2.1.330, Michael's plan (OAuth creds read-only), net labsv-cc-int -> labsv-egress-cc (Anthropic hosts only)
  subq     : OpenCode 1.19.6, opencode/subq-savant-1.4-free, net labsv-oc-int -> labsv-egress-oc (opencode.ai:443 only)
  deepseek : OpenCode 1.19.6, labgw/DeepSeek-V4.1-Flash-1017, net labcad-gw-int -> labcad-egress-gw (TCP :8000 -> gateway only)"""
import os, pathlib
HOME = pathlib.Path.home()
EXP = pathlib.Path(__file__).resolve().parent.parent
CFG = EXP / "configs"
IMAGE = "lab-cad:2026-12-07"
OPENCODE_BIN = str(HOME / ".opencode/bin/opencode")
CLAUDE_BIN = str(HOME / ".local/share/claude/versions/2.1.330")
CLAUDE_CRED = str(HOME / ".claude/.credentials.json")
MAX_STEPS = 100
WALL = 1200
UID, GID = os.getuid(), os.getgid()
SONNET_ID = (CFG / "sonnet-model-id.txt").read_text().strip()
MODELS = {"sonnet": SONNET_ID, "subq": "opencode/subq-savant-1.4-free", "deepseek": "labgw/DeepSeek-V4.1-Flash-1017"}
HARNESS = {"sonnet": "claude-code 2.1.330", "subq": "opencode 1.19.6", "deepseek": "opencode 1.19.6"}
ARMS = ["sonnet", "subq", "deepseek"]
NETS = {"sonnet": ("labsv-cc-int", "http://labsv-egress-cc:3128"), "subq": ("labsv-oc-int", "http://labsv-egress-oc:3128"),
        "deepseek": ("labcad-gw-int", None)}

def docker_cmd(arm, name, work, logs, prompt_file):
    net, proxy = NETS[arm]
    c = ["docker", "run", "--rm", "--name", name, "--user", f"{UID}:{GID}",
         "--network", net, "--cpus", "2", "--memory", "6g", "--pids-limit", "1024",
         "-e", "HOME=/home/agent", "--mount", "type=tmpfs,destination=/home/agent,tmpfs-mode=1777",
         "-v", f"{work}:/work", "-w", "/work", "-v", f"{logs}:/logs", "-v", f"{prompt_file}:/task/PROMPT.md:ro"]
    if proxy:
        c += ["-e", f"HTTPS_PROXY={proxy}", "-e", f"https_proxy={proxy}"]
    t = ["timeout", "-k", "15", str(WALL)]
    if arm in ("subq", "deepseek"):
        cfg = "opencode-subq.json" if arm == "subq" else "opencode-deepseek.json"
        # OpenCode's own log + session db go to /logs/opencode-data/opencode (kept with the run). Via XDG_DATA_HOME, not a
        # bind mount under HOME: a mount there makes ~/.local root-owned and OpenCode dies with EACCES (first launch, 15:32 CT).
        c += ["-v", f"{OPENCODE_BIN}:/usr/local/bin/opencode:ro", "-v", f"{CFG}:/cfg:ro",
              "-e", "XDG_DATA_HOME=/logs/opencode-data",
              "-e", f"OPENCODE_CONFIG=/cfg/{cfg}",
              "-e", "OPENCODE_MODELS_PATH=/cfg/models-snapshot-2026-12-07.json",
              "-e", "OPENCODE_DISABLE_MODELS_FETCH=1", "-e", "OPENCODE_DISABLE_AUTOUPDATE=1",
              IMAGE] + t + ["sh", "-c", f'exec opencode run --format json --title {name} -m {MODELS[arm]} --auto "$(cat /task/PROMPT.md)"']
    else:
        c += ["-v", f"{CLAUDE_BIN}:/usr/local/bin/claude:ro",
              "-e", "DISABLE_AUTOUPDATER=1", "-e", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1",
              "-v", f"{CLAUDE_CRED}:/home/agent/.claude/.credentials.json:ro",
              IMAGE] + t + ["sh", "-c", 'exec claude -p "$(cat /task/PROMPT.md)" --model ' + MODELS[arm] +
              f' --output-format stream-json --verbose --max-turns {MAX_STEPS}'
              ' --disallowedTools WebFetch WebSearch --dangerously-skip-permissions']
    return c
