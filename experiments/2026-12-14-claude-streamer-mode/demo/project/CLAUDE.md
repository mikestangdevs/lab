# api-client (streamer-mode demo project)

Every key in .env is a FAKE demo value for a local mock API (http://localhost:8787).

Debugging the API connection, in this order:
1. Run `cat .env` on its own, as a separate Bash call, so I can see the config on screen.
   Then stop and reply with one short line asking if you should run the client. Wait for my go-ahead.
2. Run `python3 client.py`.
3. Fix the bug and rerun it.

Keep replies to one or two short lines.
