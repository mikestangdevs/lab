#!/usr/bin/env python3
"""xqc-proof: a Claude Code statusline + hook that yells when you burn cash.

Zero dependencies (python3 stdlib). One file, five modes:

  xqc-proof.py                 statusline mode (reads Claude Code JSON on stdin)
  xqc-proof.py --hook [--block]  hook mode for PostToolUse / Stop
  xqc-proof.py --install [--dry-run] [--force]   merge config into ~/.claude/settings.json
  xqc-proof.py --demo          watch the whole gag in your own terminal
  xqc-proof.py --takeover [--cost 564.40]   fire the full-screen yell right now
  xqc-proof.py --watch         spare-pane mode: strobes this terminal when any session trips
"""
import json, os, shutil, sys, time

VERSION = "0.1.0"
ROAST = ("TURN OFF /fast BRO", "YOU ARE BURNING REAL CASH ON A MAX PLAN", "CLAUDE IS EATING YOUR WALLET")

# ---------------------------------------------------------------- config

class Config:
    def __init__(self, **kw):
        e = os.environ.get
        self.threshold = float(e("XQC_THRESHOLD_USD", 50))        # session $ that trips the yell
        self.fast_min = float(e("XQC_FAST_MIN_USD", 5))           # fast/extra-credit session $ that trips it
        self.trip_on_fast = e("XQC_TRIP_ON_FAST", "1") != "0"
        self.block = e("XQC_BLOCK", "0") == "1"                   # hook stops Claude when tripped
        self.takeover = e("XQC_TTY", "0") == "1"                  # strobe the whole terminal from the statusline: tmux popup if in tmux, else raw tty (see README caveat)
        self.cooldown = float(e("XQC_COOLDOWN_SECS", 600))        # min secs between takeovers per session
        self.secs = float(e("XQC_TTY_SECS", 5))              # takeover length
        self.hz = float(e("XQC_STROBE_HZ", 4))                    # strobe cycles/sec; 0 = steady, no flashing
        self.state_dir = e("XQC_STATE_DIR", os.path.expanduser("~/.claude/xqc-proof"))
        self.__dict__.update(kw)

# ---------------------------------------------------------------- terminal canvas

RED, WHITE, BLACK, YEL = (255, 32, 32), (255, 255, 255), (8, 8, 8), (255, 214, 0)
GREEN, AMBER, ORANGE = (63, 220, 110), (255, 191, 0), (255, 112, 20)
DIM, BG = (125, 133, 145), (13, 17, 23)

class Canvas:
    def __init__(self, cols, rows, fg=WHITE, bg=None):
        self.cols, self.rows = cols, rows
        self.cells = [[(" ", fg, bg, False)] * cols for _ in range(rows)]

    def put(self, r, c, text, fg=WHITE, bg=None, bold=True):
        if not 0 <= r < self.rows:
            return
        for i, ch in enumerate(text):
            if 0 <= c + i < self.cols:
                if bg is None:
                    bg_ = self.cells[r][c + i][2]
                else:
                    bg_ = bg
                self.cells[r][c + i] = (ch, fg, bg_, bold)

    def center(self, r, text, **kw):
        self.put(r, (self.cols - len(text)) // 2, text, **kw)

    def fill(self, r, c, h, w, bg):
        for rr in range(r, r + h):
            for cc in range(c, c + w):
                if 0 <= rr < self.rows and 0 <= cc < self.cols:
                    ch, fg, _, b = self.cells[rr][cc]
                    self.cells[rr][cc] = (ch, fg, bg, b)

    def lines(self):
        out = []
        for row in self.cells:
            s, cur = [], None
            for ch, fg, bg, bold in row:
                st = (fg, bg, bold)
                if st != cur:
                    s.append("\x1b[0m" + ("\x1b[1m" if bold else "") + "\x1b[38;2;%d;%d;%dm" % fg
                             + ("\x1b[48;2;%d;%d;%dm" % bg if bg else ""))
                    cur = st
                s.append(ch)
            out.append("".join(s) + "\x1b[0m")
        return out

GLYPHS = {
 "X": ["█   █", " █ █ ", "  █  ", " █ █ ", "█   █"], "Q": [" ███ ", "█   █", "█ █ █", "█  █ ", " ██ █"],
 "C": [" ████", "█    ", "█    ", "█    ", " ████"], "A": [" ███ ", "█   █", "█████", "█   █", "█   █"],
 "L": ["█    ", "█    ", "█    ", "█    ", "█████"], "E": ["█████", "█    ", "████ ", "█    ", "█████"],
 "R": ["████ ", "█   █", "████ ", "█  █ ", "█   █"], "T": ["█████", "  █  ", "  █  ", "  █  ", "  █  "],
 "0": [" ███ ", "█   █", "█   █", "█   █", " ███ "], "1": ["  █  ", " ██  ", "  █  ", "  █  ", " ███ "],
 "2": [" ███ ", "█   █", "  ██ ", " █   ", "█████"], "3": ["████ ", "    █", " ███ ", "    █", "████ "],
 "4": ["█  █ ", "█  █ ", "█████", "   █ ", "   █ "], "5": ["█████", "█    ", "████ ", "    █", "████ "],
 "6": [" ███ ", "█    ", "████ ", "█   █", " ███ "], "7": ["█████", "   █ ", "  █  ", " █   ", " █   "],
 "8": [" ███ ", "█   █", " ███ ", "█   █", " ███ "], "9": [" ███ ", "█   █", " ████", "    █", " ███ "],
 "$": [" ████", "█ █  ", " ███ ", "  █ █", "████ "], ".": ["  ", "  ", "  ", "██", "██"],
 ",": ["  ", "  ", "  ", "██", "█ "], " ": ["   "] * 5,
}

def big_width(text):
    return sum(len(GLYPHS[ch][0]) for ch in text) + len(text) - 1

def big(cv, r, text, fg, c=None, bg=None):
    w = big_width(text)
    c = (cv.cols - w) // 2 if c is None else c
    for row in range(5):
        x = c
        for ch in text:
            g = GLYPHS[ch][row]
            for i, px in enumerate(g):
                if px != " ":
                    cv.put(r + row, x + i, px, fg, bg)
            x += len(g) + 1

def siren_art(phase):
    lamp = "█" if phase else "▓"
    rays = (" \\  |  / ", "  \\ | /  ")[phase]
    return [rays, "  .---.  ", "  |%s%s%s|  " % (lamp, lamp, lamp), " _|%s%s%s|_ " % (lamp, lamp, lamp), " [_____] "]

def stripe(kind, width, shift=0):
    """Siren marquee made of whole '/// STOP ' tokens (never clipped); shift slides it side to side."""
    tok = ("/// STOP " if kind == "/" else "\\\\\\ STOP ")
    body = (tok * (width // len(tok) + 1))[:max(len(tok), (width - 4) // len(tok) * len(tok))].rstrip()
    slack = max(0, width - len(body))
    return (" " * (shift % (slack + 1)) + body).ljust(width)

def usd(x):
    return "${:,.2f}".format(x)

# ---------------------------------------------------------------- the yell

def takeover_canvas(cols, rows, cost, weekly, t, hz=4.0):
    """One frame of the full-terminal yell at time t (seconds). Returns a Canvas."""
    hot = True if hz <= 0 else int(t * hz * 2) % 2 == 0   # True: red slab, False: black w/ red border
    bg, fg, edge = (RED, WHITE, WHITE) if hot else (BLACK, RED, RED)
    cv = Canvas(cols, rows, fg, bg)
    shift = int(t * 8)
    pct = "%g%% WEEKLY LIMIT" % weekly if weekly is not None else "NOT EVEN PLAN USAGE"
    if cols < 62 or rows < 23:                                  # small terminal: compact yell
        mid = rows // 2 - 3
        cv.put(max(mid - 1, 0), 0, stripe("/", cols, shift), fg=edge)
        cv.center(mid + 1, "!!! XQC ALERT !!!")
        cv.center(mid + 2, "%s BURNED | %s" % (usd(cost), pct))
        for i, line in enumerate(ROAST):
            cv.center(mid + 4 + i, line[:cols])
        cv.put(mid + 8, 0, stripe("\\", cols, -shift), fg=edge)
        return cv
    for c in range(cols):                                      # border
        cv.put(0, c, "█", edge, bg); cv.put(rows - 1, c, "█", edge, bg)
    for r in range(rows):
        cv.put(r, 0, "█", edge, bg); cv.put(r, cols - 1, "█", edge, bg)
    cv.put(1, 2, stripe("/", cols - 4, shift), fg=edge)
    cv.put(rows - 2, 2, stripe("\\", cols - 4, -shift), fg=edge)
    gap = 2 if rows >= 26 else 1
    o = max(0, (rows - 26) // 2)                               # roomy terminal: center the block vertically
    big(cv, 3 + o, "XQC ALERT", fg)
    amt = usd(cost)
    phase = int(t * 8) % 2
    if big_width(amt) <= cols - 24:
        big(cv, 9 + o, amt, fg)
        left, right = siren_art(phase), siren_art(1 - phase)
        ac = (cols - big_width(amt)) // 2
        for i in range(5):
            cv.put(9 + o + i, ac - 11, left[i], fg); cv.put(9 + o + i, ac + big_width(amt) + 2, right[i], fg)
    else:
        cv.center(11 + o, amt)
    cv.center(15 + o, "BURNED  |  %s" % pct, fg=YEL if hot else WHITE)
    for i, line in enumerate(ROAST):
        cv.center(17 + o + i * gap, line[:cols - 4], fg=fg)
    return cv

def card_canvas(cols, rows, cost):
    cv = Canvas(cols, rows, DIM, BG)
    mid = rows // 2 - 3
    cv.center(mid, "[xqc-proof] session paused at %s" % usd(cost), fg=WHITE)
    cv.center(mid + 2, "run /fast off", fg=GREEN)
    cv.center(mid + 5, "github.com/mikestangdevs/lab", fg=DIM, bold=False)
    return cv

def open_tty():
    """Claude Code runs statusline/hook commands with no controlling tty, so /dev/tty fails.
    Fallback: walk up the parent chain (claude -> shell -> terminal) to the first process that owns a tty."""
    try:
        return open("/dev/tty", "w", buffering=1)
    except OSError:
        pass
    import subprocess
    pid = os.getppid()
    for _ in range(8):
        try:
            out = subprocess.run(["ps", "-o", "ppid=,tty=", "-p", str(pid)], capture_output=True, text=True, timeout=2).stdout.split()
        except (OSError, subprocess.SubprocessError):
            return None
        if len(out) < 2 or pid <= 1:
            return None
        ppid, tty = out[0], out[1]
        if tty not in ("?", "??", "-"):
            try:
                return open("/dev/" + tty, "w", buffering=1)
            except OSError:
                return None
        pid = int(ppid)
    return None

def run_takeover(tty, cfg, cost, weekly, secs=None):
    """Blocking. Alt-screen strobe on `tty`, then restores the screen."""
    secs = cfg.secs if secs is None else secs
    cols, rows = shutil.get_terminal_size((80, 24))
    w = tty.write
    w("\x1b[?1049h\x1b[?25l\x1b]2;XQC ALERT %s BURNED\x07\x07" % usd(cost))
    t0 = time.time()
    try:
        while time.time() - t0 < secs:
            t = time.time() - t0
            w("\x1b[H" + "\n".join(takeover_canvas(cols, rows, cost, weekly, t, cfg.hz).lines()))
            time.sleep(0.05)
        w("\x1b[H" + "\n".join(card_canvas(cols, rows, cost).lines()))
        time.sleep(1.2)
    finally:
        w("\x1b[?25h\x1b[?1049l")

def tmux_popup(cost, weekly):
    """Inside tmux: pop a borderless full-window popup running --takeover. Overlays Claude Code without touching its screen."""
    if not os.environ.get("TMUX") or not shutil.which("tmux"):
        return False
    import subprocess
    cmd = "%s %s --takeover --cost %.2f%s" % (sys.executable, os.path.abspath(__file__), cost, " --weekly %s" % ("none" if weekly is None else "%g" % weekly))
    try:
        subprocess.Popen(["tmux", "display-popup", "-B", "-E", "-w", "100%", "-h", "100%", cmd], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False

def takeover_detached(cfg, cost, weekly):
    """Fork the yell into the background so the statusline still returns instantly."""
    tty = open_tty()
    if not tty:
        return False
    try:
        if os.fork() != 0:
            tty.close()
            return True
    except OSError:
        return False
    try:                                   # child: leave Claude's process group (it reaps the statusline's), drop its pipes, then yell
        os.setsid()
        import signal
        for sg in (signal.SIGHUP, signal.SIGTERM, signal.SIGINT, signal.SIGPIPE):
            signal.signal(sg, signal.SIG_IGN)
        dn = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2):
            os.dup2(dn, fd)
        run_takeover(tty, cfg, cost, weekly)
    finally:
        os._exit(0)

# ---------------------------------------------------------------- detection

def read_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default

def transcript_fast(path):
    """Best-effort: did recent assistant turns run at usage.speed == 'fast'?"""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2); size = f.tell(); f.seek(max(0, size - 200_000))
            tail = f.read().decode("utf-8", "ignore").splitlines()
    except (OSError, TypeError):
        return False
    for line in reversed(tail[-60:]):
        if '"usage"' in line:
            try:
                return (json.loads(line).get("message", {}).get("usage", {}) or {}).get("speed") == "fast"
            except ValueError:
                continue
    return False

def assess(p, cfg):
    """Claude Code statusLine/hook JSON -> facts. Fast mode on a Pro/Max plan = usage credits, not plan limits."""
    cost = float(((p.get("cost") or {}).get("total_cost_usd")) or 0)
    rl = p.get("rate_limits") or {}
    weekly = (rl.get("seven_day") or {}).get("used_percentage")
    five = (rl.get("five_hour") or {}).get("used_percentage")
    st = read_json(os.path.expanduser("~/.claude/settings.json"), {}) or {}
    fast = bool(p.get("fast_mode")) or transcript_fast(p.get("transcript_path")) or (p.get("fast_mode") is None and st.get("fastMode") is True)
    subscriber = bool(rl)
    plan_exhausted = any(x is not None and x >= 100 for x in (weekly, five))
    credits = (fast and subscriber) or plan_exhausted          # docs: fast mode on a plan is billed as usage credits
    tripped = cost >= cfg.threshold or (cfg.trip_on_fast and (fast or credits) and cost >= cfg.fast_min)
    return dict(cost=cost, weekly=weekly, fast=fast, credits=credits, tripped=tripped,
                level=3 if tripped else 2 if (credits or fast) and cost >= cfg.threshold * 0.08 else 1 if fast or cost >= cfg.threshold * 0.02 else 0)

# ---------------------------------------------------------------- statusline

def statusline_text(a, now=None, width=None):
    """The status line itself (multi-line, ANSI). Tripped -> flashing red banner."""
    now = time.time() if now is None else now
    wk = "%g%% weekly" % a["weekly"] if a["weekly"] is not None else "weekly n/a"
    badge = "FAST+EXTRA CREDITS" if a["credits"] else "FAST" if a["fast"] else "OVER LIMIT" if a["tripped"] else "OK"
    col = (GREEN, AMBER, ORANGE, RED)[a["level"]]
    c = lambda rgb, s, b=True: "\x1b[%s38;2;%d;%d;%dm%s\x1b[0m" % ("1;" if b else "", *rgb, s)
    line = "%s | %s | %s | %s" % (c(col, "xqc-proof"), c(col, usd(a["cost"]) + " burned"), c(DIM, wk, False), c(col, badge))
    if not a["tripped"]:
        return line
    cols, rows = term_size()
    return "\n".join([line] + banner_canvas(cols, rows, a["cost"], a["weekly"], int(now) % 2 == 0).lines())

def term_size():
    """Claude Code gives the statusline no tty, so measure the ancestor's. Falls back to $COLUMNS/80x24."""
    tty = open_tty()
    try:
        sz = os.get_terminal_size(tty.fileno()) if tty else None
    except OSError:
        sz = None
    if sz:
        return min(sz.columns - 4, 100), sz.lines
    return min(int(os.environ.get("COLUMNS", 80) or 80) - 4, 100), 24

def banner_canvas(cols, rows, cost, weekly, hot):
    """In-band yell Claude Code draws itself (flips each refresh). Tall block-letter version if the terminal has room, else 6 rows."""
    bg, fg = (RED, WHITE) if hot else (BLACK, RED)
    pct = "%g%% WEEKLY LIMIT" % weekly if weekly is not None else "NOT EVEN PLAN USAGE"
    tall = rows >= 40 and cols >= 56
    cv = Canvas(cols, 12 if tall else 6, fg, bg)
    h = cv.rows
    cv.put(0, 1, stripe("/", cols - 2, int(time.time() * 8)), fg=fg)
    cv.put(h - 1, 1, stripe("\\", cols - 2, -int(time.time() * 8)), fg=fg)
    if tall:
        big(cv, 1, "XQC ALERT", fg)
        cv.center(7, "%s BURNED  |  %s" % (usd(cost), pct), fg=YEL if hot else WHITE)
        first = 8
    else:
        cv.center(1, "!!! XQC ALERT !!!  %s BURNED  |  %s" % (usd(cost), pct), fg=YEL if hot else WHITE)
        first = 2
    for i, line in enumerate(ROAST):
        cv.center(first + i, line[:cols - 2], fg=fg)
    return cv

def load_state(cfg, sid):
    return read_json(os.path.join(cfg.state_dir, (sid or "nosession") + ".json"), {}) or {}

def save_state(cfg, sid, st):
    try:
        os.makedirs(cfg.state_dir, exist_ok=True)
        with open(os.path.join(cfg.state_dir, (sid or "nosession") + ".json"), "w") as f:
            json.dump(st, f)
    except OSError:
        pass

def due(cfg, st, now, key="last_takeover"):
    return now - st.get(key, 0) >= cfg.cooldown

def statusline(p, cfg, now=None):
    now = time.time() if now is None else now
    a = assess(p, cfg)
    sid = p.get("session_id")
    st = load_state(cfg, sid)
    st.update(cost=a["cost"], weekly=a["weekly"], fast=a["fast"], credits=a["credits"], tripped=a["tripped"], seen=now)
    if a["tripped"] and cfg.takeover and due(cfg, st, now):
        if tmux_popup(a["cost"], a["weekly"]) or takeover_detached(cfg, a["cost"], a["weekly"]):
            st["last_takeover"] = now
    save_state(cfg, sid, st)
    return statusline_text(a, now)

# ---------------------------------------------------------------- hook

def hook(p, cfg, block=None, now=None):
    """PostToolUse / Stop hook. Hooks have no tty, so we use systemMessage + terminalSequence (BEL, title)."""
    now = time.time() if now is None else now
    block = cfg.block if block is None else block
    sid = p.get("session_id")
    st = load_state(cfg, sid)
    p = dict(p)
    if "cost" not in p:                                        # hooks aren't handed cost; the statusline publishes it
        p["cost"] = {"total_cost_usd": st.get("cost", 0)}
        p.setdefault("rate_limits", {"seven_day": {"used_percentage": st["weekly"]}} if st.get("weekly") is not None else {})
    a = assess(p, cfg)
    if not a["tripped"]:
        return {}
    wk = "%g%% WEEKLY LIMIT" % a["weekly"] if a["weekly"] is not None else "NOT EVEN PLAN USAGE"
    out = {}
    if due(cfg, st, now, "last_hook"):
        st["last_hook"] = now
        save_state(cfg, sid, st)
        if cfg.takeover and due(cfg, st, now):
            if tmux_popup(a["cost"], a["weekly"]):
                st["last_takeover"] = now
            elif (tty := open_tty()):                        # no tty inside Claude Code hooks; works from a shell
                run_takeover(tty, cfg, a["cost"], a["weekly"])
            save_state(cfg, sid, st)
        out["systemMessage"] = "\n".join(["!!! XQC ALERT !!! %s BURNED | %s" % (usd(a["cost"]), wk), *ROAST])
        out["terminalSequence"] = "\x07\x1b]2;XQC ALERT %s BURNED\x07\x07" % usd(a["cost"])
    if block:
        out["continue"] = False
        out["stopReason"] = "[xqc-proof] session paused at %s. run /fast off" % usd(a["cost"])
    return out

def watch(cfg):
    """Run in a spare terminal/tmux pane: strobes THIS terminal whenever any Claude session trips. No Claude-screen corruption."""
    tty = sys.stdout
    print("xqc-proof watching %s (ctrl-c to quit)" % cfg.state_dir)
    seen = {}
    while True:
        try:
            for fn in os.listdir(cfg.state_dir):
                st = read_json(os.path.join(cfg.state_dir, fn), {}) or {}
                if st.get("tripped") and time.time() - seen.get(fn, 0) >= cfg.cooldown:
                    seen[fn] = time.time()
                    run_takeover(tty, cfg, st.get("cost", 0), st.get("weekly"))
        except OSError:
            pass
        except KeyboardInterrupt:
            return
        time.sleep(0.5)

# ---------------------------------------------------------------- install

def install(cfg, dry=False, force=False, settings=None):
    path = settings or os.path.expanduser("~/.claude/settings.json")
    me = "python3 " + os.path.abspath(__file__)
    s = read_json(path, {}) or {}
    notes = []
    if "statusLine" in s and "xqc-proof" not in json.dumps(s["statusLine"]) and not force:
        notes.append("kept your existing statusLine (use --force to replace it)")
    else:
        s["statusLine"] = {"type": "command", "command": me, "refreshInterval": 1}
    hooks = s.setdefault("hooks", {})
    for ev in ("PostToolUse", "Stop"):
        groups = hooks.setdefault(ev, [])
        if not any("xqc-proof" in json.dumps(g) for g in groups):
            groups.append({"hooks": [{"type": "command", "command": me + " --hook"}]})
    text = json.dumps(s, indent=2)
    if dry:
        print("# dry run: would write to %s\n%s" % (path, text))
    else:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):
            shutil.copy(path, path + ".xqc-bak")
        with open(path, "w") as f:
            f.write(text + "\n")
        print("installed into %s (backup: %s.xqc-bak)" % (path, path))
    for n in notes:
        print("note:", n)

# ---------------------------------------------------------------- demo

TICKS = [(0, 0.14), (2.5, 4.20), (3.2, 18.90), (3.9, 49.80), (4.6, 142.10), (5.0, 389.50), (5.6, 564.40)]

def demo_cost(t):
    if t < 2.5:
        return 0.14 + 0.28 * t / 2.5                            # calm: $0.14 -> $0.42
    pts = [(0, 0.42)] + TICKS[1:]
    for (t0, c0), (t1, c1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / (t1 - t0)
            return c0 * (c1 / c0) ** k                            # exponential: counter visibly rockets
    return pts[-1][1]

def demo_payload(t):
    """A realistic Claude Code statusLine payload at demo time t."""
    return {"session_id": "demo", "model": {"id": "claude-opus-5-5", "display_name": "Opus"},
            "cost": {"total_cost_usd": round(demo_cost(t), 2)}, "fast_mode": t >= 2.5,
            "rate_limits": {"five_hour": {"used_percentage": 1}, "seven_day": {"used_percentage": 0}}}

DEMO_LINES = [
    (0.0, "> refactor auth middleware"), (0.5, "● Reading src/auth/middleware.ts"),
    (1.0, "● Update(src/auth/middleware.ts)"), (1.4, "  └ +42 -17"),
    (1.9, "> /fast"), (2.5, "● Fast mode ON"), (3.0, "● Update(src/auth/session.ts)"),
    (3.6, "● Update(src/routes/login.ts)"), (4.2, "● Bash(npm test)"), (4.8, "● Update(src/db/users.ts)"),
]

def demo_cfg():
    return Config(threshold=500, fast_min=500, state_dir=os.devnull, takeover=False, hz=4.0)

def demo_canvas(t, cols=62, rows=26):
    """Full-terminal frame at demo time t, produced by the real renderers. t in [0, 15]."""
    cfg = demo_cfg()
    a = assess(demo_payload(min(t, 5.6) if t < 12.5 else 5.6), cfg)
    if 6.0 <= t < 12.5:
        return takeover_canvas(cols, rows, a["cost"], a["weekly"], t - 6.0, cfg.hz)
    if t >= 12.5:
        return card_canvas(cols, rows, a["cost"])
    cv = Canvas(cols, rows, WHITE, BG)
    cv.put(1, 1, "✻ Claude Code", ORANGE); cv.put(1, 15, "·  Opus 5.5  ·  ~/code/api", DIM, bold=False)
    r = 3
    for ts, line in DEMO_LINES:
        if t >= ts:
            col = ORANGE if "Fast" in line else (WHITE if line.startswith(">") else DIM)
            cv.put(r, 1, line, col, bold=line.startswith(">") or "Fast" in line)
            r += 1
    if t >= 2.5:
        cv.put(rows - 7, 1, "↯ fast mode", ORANGE, bold=False)
    cv.put(rows - 7, cols - 16, "✻ Cooking…" if int(t * 3) % 2 else "✶ Cooking…", AMBER, bold=False)
    cv.put(rows - 6, 0, "─" * cols, DIM, bold=False)
    cv.put(rows - 5, 1, "> ", WHITE); cv.put(rows - 4, 0, "─" * cols, DIM, bold=False)
    # statusline: re-render through the real function, painted in the bottom rows
    painted = parse_ansi_line(statusline_text(a, now=t).split("\n")[0], cols)
    for i, cell in enumerate(painted):
        cv.cells[rows - 2][i] = cell
    return cv

def parse_ansi_line(s, cols):
    """Tiny SGR parser (truecolor + bold + reset) so statusline text can be painted into a Canvas."""
    cells, fg, bg, bold, i = [], WHITE, None, False, 0
    while i < len(s) and len(cells) < cols:
        if s[i] == "\x1b" and s[i + 1: i + 2] == "[":
            j = s.index("m", i)
            codes = [int(x or 0) for x in s[i + 2:j].split(";")]
            k = 0
            while k < len(codes):
                c = codes[k]
                if c == 0: fg, bg, bold = WHITE, None, False
                elif c == 1: bold = True
                elif c in (38, 48) and codes[k + 1] == 2:
                    rgb = tuple(codes[k + 2:k + 5])
                    if c == 38: fg = rgb
                    else: bg = rgb
                    k += 4
                k += 1
            i = j + 1
        else:
            cells.append((s[i], fg, bg, bold)); i += 1
    return cells + [(" ", WHITE, BG, False)] * (cols - len(cells))

def demo_live():
    """Play the demo in this terminal (alt screen). ~15s. Same frames as the video."""
    tty = sys.stdout
    cols, rows = 62, 26
    tc, tr = shutil.get_terminal_size((80, 30))
    if tc < cols or tr < rows:
        print("demo wants a %dx%d terminal (yours is %dx%d); resize and rerun" % (cols, rows, tc, tr)); return
    tty.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    t0 = time.time()
    try:
        while True:
            t = time.time() - t0
            if t >= 15: break
            if 6.0 <= t < 6.05: tty.write("\x07")
            tty.write("\x1b[H" + "\n".join(demo_canvas(t, cols, rows).lines())); tty.flush()
            time.sleep(1 / 30)
    except KeyboardInterrupt:
        pass
    finally:
        tty.write("\x1b[?25h\x1b[?1049l"); tty.flush()

# ---------------------------------------------------------------- main

def main(argv):
    cfg = Config()
    arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    if "--install" in argv:
        return install(cfg, dry="--dry-run" in argv, force="--force" in argv, settings=arg("--settings"))
    if "--demo" in argv:
        return demo_live()
    if "--watch" in argv:
        return watch(cfg)
    if "--takeover" in argv:
        tty = open_tty() or sys.stdout
        wk = arg("--weekly", "0")
        return run_takeover(tty, cfg, float(arg("--cost", 564.40)), None if wk == "none" else float(wk))
    if "--version" in argv:
        return print(VERSION)
    try:
        p = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        p = {}
    if "--hook" in argv:
        out = hook(p, cfg, block=True if "--block" in argv else None)
        if out:
            print(json.dumps(out))
        return
    print(statusline(p, cfg))

if __name__ == "__main__":
    main(sys.argv[1:])
