"""Egress allowlist for v2 agent containers (they sit on an --internal docker network with no route out).
:8000  plain TCP forward to the DeepSeek gateway 10.20.10.19:8000 (DeepSeek arms use http://labv2-egress:8000)
:3128  HTTP CONNECT proxy that only opens tunnels to Anthropic API/auth hosts on 443 (Opus arm, via HTTPS_PROXY)
Every connection (allowed or denied) is logged as one JSON line to /log/egress.jsonl."""
import asyncio, json, time
GW = ("10.20.10.19", 8000)
ALLOW = {"api.anthropic.com", "console.anthropic.com", "platform.claude.com", "claude.ai", "mcp-proxy.anthropic.com"}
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

async def gw(cr, cw):
    peer = cw.get_extra_info("peername")[0]
    try: ur, uw = await asyncio.open_connection(*GW)
    except Exception as e:
        log(kind="gw", peer=peer, ok=False, err=str(e)); cw.close(); return
    log(kind="gw", peer=peer, ok=True)
    await splice(cr, cw, ur, uw)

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

async def main():
    a = await asyncio.start_server(gw, "0.0.0.0", 8000)
    b = await asyncio.start_server(connect, "0.0.0.0", 3128)
    log(kind="start")
    await asyncio.gather(a.serve_forever(), b.serve_forever())
asyncio.run(main())
