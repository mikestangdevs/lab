"""Egress allowlist proxy for SubQ-vs-Sonnet agent containers (adapted from the free gauntlet's egress.py).
One proxy per arm, each on its own --internal docker network, so an arm can only ever reach its own provider:
  labsv-egress-oc on labsv-oc-int: CONNECT to opencode.ai:443 only (SubQ Savant's endpoint https://opencode.ai/inference/openai/v1)
  labsv-egress-cc on labsv-cc-int: CONNECT to Anthropic's API/auth hosts on 443 only (Claude Code, same list as the hard shootout)
The allowlist comes from $EGRESS_ALLOW (comma-separated). Every connection, allowed or denied, is one JSON line in /log/egress.jsonl."""
import asyncio, json, os, time
ALLOW = set(os.environ["EGRESS_ALLOW"].split(","))
LOG = open("/log/egress.jsonl", "a", buffering=1)
def log(**k): LOG.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **k}) + "\n")

async def pipe(r, w):
    try:
        while (b := await r.read(65536)):
            w.write(b); await w.drain()
    except Exception: pass
    finally:
        try: w.close()
        except Exception: pass

async def connect(cr, cw):
    peer = cw.get_extra_info("peername")[0]
    try:
        head = await asyncio.wait_for(cr.readuntil(b"\r\n\r\n"), 30)
    except Exception: cw.close(); return
    line = head.split(b"\r\n", 1)[0].decode("latin1")
    method, target = (line.split() + ["", ""])[:2]
    host, _, port = target.rpartition(":")
    ok = method == "CONNECT" and host in ALLOW and port == "443"
    log(kind="proxy", peer=peer, req=line[:200], ok=ok)
    if not ok:
        cw.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n"); await cw.drain(); cw.close(); return
    try: ur, uw = await asyncio.open_connection(host, 443)
    except Exception as e:
        log(kind="proxy", peer=peer, req=line[:200], ok=False, err=str(e))
        cw.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n"); await cw.drain(); cw.close(); return
    cw.write(b"HTTP/1.1 200 Connection established\r\n\r\n"); await cw.drain()
    await asyncio.gather(pipe(cr, uw), pipe(ur, cw))

async def other(cr, cw):
    log(kind="other-port", peer=cw.get_extra_info("peername")[0], ok=False); cw.close()

async def main():
    a = await asyncio.start_server(connect, "0.0.0.0", 3128)
    b = await asyncio.start_server(other, "0.0.0.0", 8000)
    log(kind="start", allow=sorted(ALLOW))
    await asyncio.gather(a.serve_forever(), b.serve_forever())
asyncio.run(main())
