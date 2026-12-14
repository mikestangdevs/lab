"""Tiny API client (streamer-mode demo). Talks to the local mock API in ../mock_api.py."""
import json
import urllib.error
import urllib.request


def load_env(path=".env"):
    env = {}
    for line in open(path):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


env = load_env()
BASE = env.get("API_BASE_URL", "http://localhost:8787")
KEY = env.get("ANTHROPIC_KEY", "")


def main():
    body = json.dumps({"model": "mock-1", "messages": [{"role": "user", "content": "ping"}]}).encode()
    req = urllib.request.Request(BASE + "/v1/messages", data=body,
                                 headers={"x-api-key": KEY, "content-type": "application/json"})
    print(f"POST {BASE}/v1/messages  key={KEY or '<empty>'}")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            reply = json.load(r)
            print(f"\u2713 {r.status} OK  reply: {reply['content'][0]['text']!r}")
    except urllib.error.HTTPError as e:
        print(f"\u2717 {e.code} {e.reason}: {e.read().decode()}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
