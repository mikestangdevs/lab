"""Docker command builders for every v2 harness. All arms: same base image, same mounts,
same limits, fresh tmpfs HOME, per-run config only (no global opencode/claude/hermes/freehand config)."""
import os, pathlib
HOME = pathlib.Path.home()
EXP = pathlib.Path(__file__).resolve().parent.parent
CFG = EXP / "configs"
OPENCODE_BIN = str(HOME / ".opencode/bin/opencode")
CLAUDE_BIN = str(HOME / ".local/share/claude/versions/2.1.330")
CLAUDE_CRED = str(HOME / ".claude/.credentials.json")
GW = "http://labv2-egress:8000"   # egress.py forwards to the gateway 10.20.10.19:8000
NET = "labv2-int"   # --internal docker network: the only way out is labv2-egress (gateway + Anthropic allowlist)
PROXY = "http://labv2-egress:3128"
GW_MODEL = "DeepSeek-V4.1-Flash-1017"
MAX_STEPS = 100
UID, GID = os.getuid(), os.getgid()

ARMS = {
    "ds-opencode": "opencode", "ds-claude": "claude-gw", "ds-hermes": "hermes", "ds-freehand": "freehand",
    "opus-claude": "claude-opus",
}

def docker_cmd(arm, name, work, logs, image, prompt_file, wall):
    h = ARMS[arm]
    c = ["docker", "run", "--rm", "--name", name, "--user", f"{UID}:{GID}",
         "--network", NET, "--cpus", "2", "--memory", "6g", "--pids-limit", "1024",
         "-e", "HOME=/home/agent", "--mount", "type=tmpfs,destination=/home/agent,tmpfs-mode=1777",
         "-v", f"{work}:/work", "-w", "/work", "-v", f"{logs}:/logs",
         "-v", f"{prompt_file}:/task/PROMPT.md:ro", "-v", f"{CFG}:/cfg:ro"]
    t = ["timeout", "-k", "15", str(wall)]
    if h == "opencode":
        c += ["-v", f"{OPENCODE_BIN}:/usr/local/bin/opencode:ro",
              "-e", "OPENCODE_CONFIG=/cfg/opencode.json",
              "-e", "OPENCODE_MODELS_PATH=/cfg/models-snapshot-2026-12-05.json",
              "-e", "OPENCODE_DISABLE_MODELS_FETCH=1", "-e", "OPENCODE_DISABLE_AUTOUPDATE=1",
              image] + t + ["sh", "-c", f'exec opencode run --format json --title {name} -m labgw/{GW_MODEL} --auto "$(cat /task/PROMPT.md)"']
    elif h in ("claude-gw", "claude-opus"):
        c += ["-v", f"{CLAUDE_BIN}:/usr/local/bin/claude:ro",
              "-e", "DISABLE_AUTOUPDATER=1", "-e", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"]
        if h == "claude-gw":
            # per-run env only (SOP "Claude Code with DeepSeek" section 4); no credentials mounted
            c += ["-e", f"ANTHROPIC_BASE_URL={GW}", "-e", "ANTHROPIC_AUTH_TOKEN=lab-placeholder",
                  "-e", "ANTHROPIC_MODEL=deepseek-flash",
                  "-e", "ANTHROPIC_DEFAULT_OPUS_MODEL=deepseek-flash", "-e", "ANTHROPIC_DEFAULT_SONNET_MODEL=deepseek-flash",
                  "-e", "ANTHROPIC_DEFAULT_HAIKU_MODEL=deepseek-flash", "-e", "CLAUDE_CODE_SUBAGENT_MODEL=deepseek-flash"]
            model = "deepseek-flash"
        else:
            c += ["-v", f"{CLAUDE_CRED}:/home/agent/.claude/.credentials.json:ro",
                  "-e", f"HTTPS_PROXY={PROXY}", "-e", f"https_proxy={PROXY}"]
            model = "opus"
        c += [image] + t + ["sh", "-c", 'exec claude -p "$(cat /task/PROMPT.md)" --model ' + model +
              f' --output-format stream-json --verbose --max-turns {MAX_STEPS}'
              ' --disallowedTools WebFetch WebSearch --dangerously-skip-permissions']
    elif h == "hermes":
        c += ["-e", "HERMES_HOME=/logs/hermes_home", "-e", f"HERMES_MAX_ITERATIONS={MAX_STEPS}",
              "-e", "OPENAI_API_KEY=lab-placeholder", image] + t + ["sh", "-c",
              "mkdir -p $HERMES_HOME && cp /cfg/hermes-config.yaml $HERMES_HOME/config.yaml && "
              f'exec hermes -z "$(cat /task/PROMPT.md)" --usage-file /logs/hermes-usage.json --yolo '
              f'-m {GW_MODEL} --provider custom --reasoning high']  # hermes default 'medium' is rejected by the gateway (HTTP 400)
    elif h == "freehand":
        c += ["-i", "-e", "FREEHAND_HOME=/logs/freehand_home", "-e", "LABGW_KEY=lab-placeholder", image] + t + [
              "/opt/freehand/bin/python", "-c",
              # FreeHand has no CLI/user setting for the loop cap in headless mode (DEFAULT_CONFIG max_turns=1000); set it to MAX_STEPS
              f"import sys; import freehand.runtime.agent as a; a.DEFAULT_CONFIG['max_turns']={MAX_STEPS}; from freehand.cli import main; sys.argv[0]='freehand'; sys.exit(main())",
              "--provider", "openai-chat", "--api-base", f"{GW}/v1", "--model", GW_MODEL,
              "--api-key-env", "LABGW_KEY", "-p", "-", "--json"]
    return c, h == "freehand"   # second value: prompt goes on stdin
