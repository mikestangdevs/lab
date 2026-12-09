"""Docker command builder for the muse-ember real-bugs run (copied from the free gauntlet harness.py, unchanged except: proxy host labme-egress, models snapshot 2026-12-09, muse-ember arm). Original: free gauntlet (copied from the hard shootout harness.py, opencode branch only, adapted).
Same base/task images, same mounts, same limits (2 CPU / 6 GB / 1024 pids), fresh tmpfs HOME, per-run config only.
Differences vs the hard shootout ds-opencode arm: model = opencode/<free id> instead of labgw/DeepSeek-V4.1-Flash-1017;
network labfg-int whose only exit is labfg-egress (CONNECT to opencode.ai:443 only) via HTTPS_PROXY; models snapshot
pinned 2026-12-07; opencode.json without the labgw provider block (otherwise identical: steps 100, same permissions)."""
import os, pathlib
HOME = pathlib.Path.home()
EXP = pathlib.Path(__file__).resolve().parent.parent
CFG = EXP / "configs"
OPENCODE_BIN = str(HOME / ".opencode/bin/opencode")
NET = "labfg-int"
PROXY = "http://labme-egress:3128"
MAX_STEPS = 100
UID, GID = os.getuid(), os.getgid()

MODELS = {   # arm -> OpenCode model id (all served by OpenCode at https://opencode.ai/inference/openai/v1)
    "subq-savant": "opencode/subq-savant-1.4-free",
    "muse-ember": "opencode/muse-ember-1.1-free",
    "tinsel-alpha": "opencode/tinsel-alpha-free",
    "seaglass-alpha": "opencode/seaglass-alpha-free",
    "tidepool-alpha": "opencode/tidepool-alpha-free",
    "iceman": "opencode/iceman-free",
    "flint-40b": "opencode/flint-40b-free",
    "hy4-flash": "opencode/hy4-flash-free",
    "mimo-v2.6-flash": "opencode/mimo-v2.6-flash-free",
    "nemotron-lightning": "opencode/nemotron-3.5-lightning-free",
    "nemotron-super-vl": "opencode/nemotron-3.5-super-vl-free",
    "deepseek-free": "opencode/deepseek-v4.1-flash-free",
}

def docker_cmd(arm, name, work, logs, image, prompt_file, wall):
    model = MODELS[arm]
    c = ["docker", "run", "--rm", "--name", name, "--user", f"{UID}:{GID}",
         "--network", NET, "--cpus", "2", "--memory", "6g", "--pids-limit", "1024",
         "-e", "HOME=/home/agent", "--mount", "type=tmpfs,destination=/home/agent,tmpfs-mode=1777",
         "-v", f"{work}:/work", "-w", "/work", "-v", f"{logs}:/logs",
         "-v", f"{prompt_file}:/task/PROMPT.md:ro", "-v", f"{CFG}:/cfg:ro"]
    t = ["timeout", "-k", "15", str(wall)]
    c += ["-v", f"{OPENCODE_BIN}:/usr/local/bin/opencode:ro",
          "-e", "OPENCODE_CONFIG=/cfg/opencode.json",
          "-e", "OPENCODE_MODELS_PATH=/cfg/models-snapshot-2026-12-09.json",
          "-e", "OPENCODE_DISABLE_MODELS_FETCH=1", "-e", "OPENCODE_DISABLE_AUTOUPDATE=1",
          "-e", f"HTTPS_PROXY={PROXY}", "-e", f"https_proxy={PROXY}",
          image] + t + ["sh", "-c", f'exec opencode run --format json --title {name} -m {model} --auto "$(cat /task/PROMPT.md)"']
    return c, False
