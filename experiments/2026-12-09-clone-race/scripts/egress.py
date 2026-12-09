"""Egress allowlist for clone-race agent containers (copied from the muse-ember real-bugs egress.py, ALLOW widened to the
union of the two arms' hosts: OpenCode's hosted inference opencode.ai for Ember, and the Anthropic API/auth hosts the
hard shootout's opus-claude arm used). Agents sit on the --internal docker network labfg-int with no route out; the only
reachable host is labcr-egress. :3128 HTTP CONNECT proxy to ALLOW hosts on 443 only. Every connection (allowed or denied)
is logged as one JSON line to /log/egress.jsonl."""
import asyncio, json, time
ALLOW = {"opencode.ai", "api.anthropic.com", "console.anthropic.com", "platform.claude.com", "claude.ai", "mcp-proxy.anthropic.com"}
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
    try: head = await asyncio.wait_for(cr.readuntil(b"\r\n\r\n"), 30)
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

async def main():
    a = await asyncio.start_server(connect, "0.0.0.0", 3128)
    log(kind="start", allow=sorted(ALLOW))
    await a.serve_forever()
asyncio.run(main())
