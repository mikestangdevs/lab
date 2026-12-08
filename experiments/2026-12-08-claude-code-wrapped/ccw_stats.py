#!/usr/bin/env python3
"""claude code wrapped: stats engine (stdlib only).

Reads Claude Code session logs (~/.claude/projects/**/*.jsonl) and prints one JSON
object of aggregates. No message text ever leaves this function except the counts of
meme words. Streak + busiest-day logic ported from gabriel-pineda/git-wrapped-api
(src/pages/api/stats.ts, MIT).
"""
import argparse, collections, datetime as dt, json, os, re, sys
from zoneinfo import ZoneInfo

IDLE_CUT_S = 30 * 60
MEME_WORDS = ["no", "nope", "stop", "wtf", "wrong", "ugh", "bruh"]
MEME_MAX_CHARS = 280  # longer prompts are mostly pasted logs/specs, not things you typed at it
MEME_RE = re.compile(r"\b(" + "|".join(MEME_WORDS) + r")\b", re.I)
# ported from upstream WEEKDAY_NAMES (python weekday(): Monday=0)
WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def parse_since(s, tz):
    if not s or s == "all":
        return None
    now = dt.datetime.now(tz)
    m = re.fullmatch(r"(\d+)d", s)
    if m:
        return now - dt.timedelta(days=int(m.group(1)))
    return dt.datetime.fromisoformat(s).replace(tzinfo=tz)


def ts(d):
    t = d.get("timestamp")
    if not t:
        return None
    try:
        return dt.datetime.fromisoformat(t.replace("Z", "+00:00"))
    except ValueError:
        return None


def project_label(top_dir, home_prefix):
    # "-home-alice-my-app" -> "my-app"; "-home-alice" -> "~"
    if top_dir == home_prefix:
        return "~ (home)"
    if top_dir.startswith(home_prefix + "-"):
        return top_dir[len(home_prefix) + 1:]
    return top_dir.lstrip("-")


def human_text(d):
    """Text the human typed, or None. Excludes tool results, slash commands, meta/system prompts."""
    if d.get("type") != "user" or d.get("isSidechain") or d.get("isMeta"):
        return None
    if "promptSource" in d and d.get("promptSource") != "typed":
        return None
    origin = d.get("origin")
    if isinstance(origin, dict) and origin.get("kind") not in (None, "human"):
        return None
    c = (d.get("message") or {}).get("content")
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return None
        c = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    if not isinstance(c, str) or not c.strip() or c.lstrip().startswith("<"):
        return None
    return c


def compute(root, since=None, tz=ZoneInfo("UTC")):
    root = os.path.expanduser(root)
    tops = [p for p in os.listdir(root) if os.path.isdir(os.path.join(root, p))]
    home_prefix = min((t for t in tops if t.startswith("-home-") and t.count("-") == 2), key=len, default="-home-x")
    seen_msg, seen_tool = set(), set()
    tok = collections.Counter()
    tools, models = collections.Counter(), collections.Counter()
    meme = collections.Counter()
    prompts = 0
    sess_times = collections.defaultdict(list)  # main session file -> [datetimes]
    sess_proj = {}
    files = 0
    for dirpath, _, fnames in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        top = rel.split(os.sep)[0]
        is_sub = "subagents" in rel.split(os.sep)
        for fn in fnames:
            if not fn.endswith(".jsonl"):
                continue
            files += 1
            path = os.path.join(dirpath, fn)
            key = None if is_sub else path
            if key:
                sess_proj[key] = project_label(top, home_prefix)
            with open(path, "rb") as fh:
                for raw in fh:
                    if b'"assistant"' not in raw and b'"user"' not in raw:
                        continue
                    try:
                        d = json.loads(raw)
                    except ValueError:
                        continue
                    typ = d.get("type")
                    if typ not in ("user", "assistant"):
                        continue
                    t = ts(d)
                    if t is None or (since and t < since):
                        continue
                    if key:
                        sess_times[key].append(t)
                    if typ == "user":
                        txt = human_text(d) if key else None
                        if txt is not None:
                            prompts += 1
                            for w in (MEME_RE.findall(txt) if len(txt) <= MEME_MAX_CHARS else []):
                                meme[w.lower()] += 1
                        continue
                    m = d.get("message") or {}
                    mid = (m.get("id"), d.get("requestId"))
                    if mid not in seen_msg:
                        seen_msg.add(mid)
                        u = m.get("usage") or {}
                        tok["input"] += u.get("input_tokens", 0) or 0
                        tok["output"] += u.get("output_tokens", 0) or 0
                        tok["cache_write"] += u.get("cache_creation_input_tokens", 0) or 0
                        tok["cache_read"] += u.get("cache_read_input_tokens", 0) or 0
                        if m.get("model") and not m["model"].startswith("<"):
                            models[m["model"]] += 1
                    for b in m.get("content") or []:
                        if isinstance(b, dict) and b.get("type") == "tool_use":
                            bid = b.get("id") or (mid, b.get("name"))
                            if bid not in seen_tool:
                                seen_tool.add(bid)
                                tools[b.get("name", "?")] += 1

    # active time. per main session: consecutive events <= 30 min apart form active
    # intervals (subagent files are skipped; they run inside their parent's time).
    # hours = wall-clock UNION of those intervals, so parallel sessions are not double counted.
    def union(iv):
        out = []
        for a, b in sorted(iv):
            if out and a <= out[-1][1]:
                out[-1][1] = max(out[-1][1], b)
            else:
                out.append([a, b])
        return out

    all_iv, proj_iv = [], collections.defaultdict(list)
    longest = (0, None, None)
    sessions = 0
    for k, times in sess_times.items():
        times.sort()
        sessions += 1
        run_start = prev = times[0]
        for t in times[1:] + [None]:
            if t is not None and (t - prev).total_seconds() <= IDLE_CUT_S:
                prev = t
                continue
            if prev > run_start:
                all_iv.append((run_start, prev)); proj_iv[sess_proj[k]].append((run_start, prev))
                secs = (prev - run_start).total_seconds()
                if secs > longest[0]:
                    longest = (secs, sess_proj[k], run_start.astimezone(tz).date().isoformat())
            if t is not None:
                run_start = prev = t
    merged = union(all_iv)
    total_secs = sum((b - a).total_seconds() for a, b in merged)
    proj_secs = collections.Counter({p: sum((b - a).total_seconds() for a, b in union(iv)) for p, iv in proj_iv.items()})
    hour_secs, wday_secs, day_secs = collections.Counter(), collections.Counter(), collections.Counter()
    for a, b in merged:  # split each interval at local hour boundaries
        cur = a.astimezone(tz); end = b.astimezone(tz)
        while cur < end:
            nxt = min(end, (cur.replace(minute=0, second=0, microsecond=0) + dt.timedelta(hours=1)))
            g = (nxt - cur).total_seconds()
            hour_secs[cur.hour] += g; wday_secs[cur.weekday()] += g; day_secs[cur.date()] += g
            cur = nxt

    # longest daily streak (ported from upstream's contribution-streak loop)
    streak = best = 0
    prev = None
    for day in sorted(day_secs):
        streak = streak + 1 if prev and (day - prev).days == 1 else 1
        best = max(best, streak)
        prev = day

    busiest_day = max(day_secs.items(), key=lambda x: x[1], default=(None, 0))
    first = min((t[0] for t in sess_times.values() if t), default=None)
    last = max((t[-1] for t in sess_times.values() if t), default=None)
    return {
        "range": {"since": since.isoformat() if since else None,
                  "first_event": first.astimezone(tz).isoformat() if first else None,
                  "last_event": last.astimezone(tz).isoformat() if last else None,
                  "tz": str(tz)},
        "files_scanned": files,
        "sessions": sessions,
        "active_hours": round(total_secs / 3600, 1),
        "tokens": dict(tok, total=sum(tok.values())),
        "assistant_messages": len(seen_msg),
        "tool_calls": sum(tools.values()),
        "top_tools": tools.most_common(5),
        "top_projects": [(p, round(s / 3600, 1)) for p, s in proj_secs.most_common(5)],
        "longest_session": {"hours": round(longest[0] / 3600, 1), "project": longest[1], "date": longest[2]},
        "busiest_weekday": WEEKDAY_NAMES[max(wday_secs, key=wday_secs.get)] if wday_secs else None,
        "busiest_hour": max(hour_secs, key=hour_secs.get) if hour_secs else None,
        "hour_histogram": [round(hour_secs.get(h, 0) / 3600, 2) for h in range(24)],
        "busiest_day": {"date": busiest_day[0].isoformat() if busiest_day[0] else None, "hours": round(busiest_day[1] / 3600, 1)},
        "active_days": len(day_secs),
        "longest_streak_days": best,
        "human_prompts": prompts,
        "meme": {"words": MEME_WORDS, "max_prompt_chars": MEME_MAX_CHARS, "total": sum(meme.values()), "by_word": meme.most_common()},
        "models": models.most_common(5),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="claude code wrapped: stats JSON from ~/.claude/projects")
    ap.add_argument("--dir", default="~/.claude/projects")
    ap.add_argument("--since", default="all", help="7d | 365d | YYYY-MM-DD | all")
    ap.add_argument("--tz", default=None, help="IANA zone for weekday/hour (default: system local)")
    a = ap.parse_args(argv)
    tz = ZoneInfo(a.tz) if a.tz else dt.datetime.now().astimezone().tzinfo
    s = compute(a.dir, parse_since(a.since, tz), tz)
    s["label"] = "all time" if a.since == "all" else ("last " + a.since[:-1] + " days" if a.since.endswith("d") else "since " + a.since)
    json.dump(s, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
