#!/usr/bin/env python3
"""A logging HTTP proxy for the study: every CONNECT (HTTPS) and plain HTTP
request is written to LOG (time, method, host, port, the client's port) and
passed on to the container's own proxy (UPSTREAM, host:port), or straight to
the target when UPSTREAM is "direct". It sees host names only, never the
content of HTTPS. usage: logproxy.py LISTEN_PORT LOG UPSTREAM"""
import asyncio
import json
import sys
import time

PORT, LOG, UP = int(sys.argv[1]), sys.argv[2], sys.argv[3]


def log(**kw):
    kw["t"] = round(time.time(), 3)
    with open(LOG, "a") as f:
        f.write(json.dumps(kw) + "\n")


async def pipe(r, w):
    try:
        while True:
            data = await r.read(65536)
            if not data:
                break
            w.write(data)
            await w.drain()
    except Exception:
        pass
    finally:
        try:
            w.close()
        except Exception:
            pass


async def handle(cr, cw):
    try:
        head = await cr.readuntil(b"\r\n\r\n")
    except Exception:
        cw.close()
        return
    line = head.split(b"\r\n", 1)[0].decode("latin-1")
    method, target, _v = (line.split(" ") + ["", ""])[:3]
    if method == "CONNECT":
        host, _, port = target.rpartition(":")
    else:
        rest = target.split("://", 1)[-1]
        hp = rest.split("/", 1)[0]
        host, _, port = hp.partition(":")
        port = port or "80"
    log(method=method, host=host.strip("[]").lower(), port=int(port or 0), client=cw.get_extra_info("peername")[1])
    try:
        if UP == "direct":
            ur, uw = await asyncio.open_connection(host.strip("[]"), int(port))
            if method == "CONNECT":
                cw.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
            else:
                uw.write(head)
        else:
            uh, _, up = UP.rpartition(":")
            ur, uw = await asyncio.open_connection(uh, int(up))
            uw.write(head)                      # the upstream proxy answers the CONNECT itself
        await uw.drain()
    except Exception as e:
        log(method="error", host=host, port=int(port or 0), error=str(e)[:100])
        cw.close()
        return
    await asyncio.gather(pipe(cr, uw), pipe(ur, cw))


async def main():
    srv = await asyncio.start_server(handle, "127.0.0.1", PORT)
    async with srv:
        await srv.serve_forever()


asyncio.run(main())
