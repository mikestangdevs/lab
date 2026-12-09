"""Egress allowlist for free-gauntlet agent containers (copied from the hard shootout egress.py, adapted).
Agents sit on the --internal docker network labfg-int with no route out. The only reachable host is labfg-egress:
:3128  HTTP CONNECT proxy that only opens tunnels to OpenCode's hosted inference host opencode.ai on 443
       (the free models' endpoint https://opencode.ai/inference/openai/v1, from OpenCode's models.dev entry).
:8000  logged and dropped (no arm uses the DeepSeek gateway).
Everything else is unreachable. Every connection (allowed or denied) is logged as one JSON line to /log/egress.jsonl."""
import asyncio, json, time
ALLOW = {"opencode.ai"}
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

async def splice(cr, cw, ur, uw):
    await asyncio.gather(pipe(cr, uw), pipe(ur, cw))

async def connect(cr, cw):
    peer = cw.get_extra_info("peername")[0]
    try:
        head = await asyncio.wait_for(cr.readuntil(b"\r\n\r\n"), 30)
    except Exception: cw.close(); return
    line = head.split(b"\r\n", 1)[0].decode("latin1")
    parts = line.split()
    method, target = (parts + ["", ""])[:2]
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
    await splice(cr, cw, ur, uw)

async def other(cr, cw):
    log(kind="gw-port", peer=cw.get_extra_info("peername")[0], ok=False); cw.close()

async def main():
    a = await asyncio.start_server(connect, "0.0.0.0", 3128)
    b = await asyncio.start_server(other, "0.0.0.0", 8000)
    log(kind="start", allow=sorted(ALLOW))
    await asyncio.gather(a.serve_forever(), b.serve_forever())
asyncio.run(main())
