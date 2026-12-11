#!/usr/bin/env python3
"""civic-spend-audit: statistical anomaly audit for public spending CSVs.

Zero dependencies (python 3.9+ stdlib). Works on any city/government spending CSV:
columns are auto-detected and can be overridden with --amount-col, --vendor-col, ...

EVERYTHING THIS TOOL PRINTS IS A STATISTICAL ANOMALY IN PUBLIC DATA, NOT AN ACCUSATION.
anomaly != fraud. Many flags have ordinary explanations (bulk orders, one person who
does all the buying for a team, contract billing cycles, event weekends).
Individual names are redacted by default (--redact-individuals, on).
"""
import argparse, collections, csv, gzip, datetime as dt, hashlib, html, io, json, math, os, re, statistics, sys
import urllib.request

DISCLAIMER = "Statistical anomalies in public data \u2014 anomaly \u2260 fraud."
DEFAULT_THRESHOLDS = (1000, 2500, 5000, 10000)

# ---------------------------------------------------------------- columns
CANDIDATES = {
    "amount": ["item_total", "amount", "total", "payment_amount", "transaction_amount", "invoice_amount",
               "paid_amount", "dollar_amount", "value", "spend", "expenditure", "debit"],
    "vendor": ["vendor_legal_name", "vendor_name", "vendor", "merchant_name", "merchant", "payee_name",
               "payee", "supplier_name", "supplier", "vendor_common_name", "dba_name"],
    "dept": ["department_name", "dept_nm", "dept_name", "department", "agency_name", "agency", "org_name",
             "organization", "division_name", "dept"],
    "actor": ["cardholder_name", "cardholder", "card_holder", "card_nickname", "employee_name", "employee",
              "staffer", "purchaser", "user_name", "buyer"],
    "date": ["purchase_date", "transaction_date", "txn_date", "payment_date", "post_date", "posting_date",
             "invoice_date", "check_date", "date"],
    "txn": ["bank_transaction_identification_number", "txn_number", "transaction_number", "transaction_id",
            "txn_id", "payment_id", "invoice_number", "check_number"],
    "desc": ["description", "item_description", "object_name", "expense_category", "category", "object_category_name"],
}
REQUIRED = ("amount", "vendor", "date")


def norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


def detect_columns(headers, overrides=None):
    """map role -> actual header. overrides win; first candidate (by priority) present wins."""
    by_norm = {norm_header(h): h for h in headers}
    out = {}
    for role, cands in CANDIDATES.items():
        for c in cands:
            if c in by_norm:
                out[role] = by_norm[c]
                break
    for role, name in (overrides or {}).items():
        if name:
            if name in headers:
                out[role] = name
            elif norm_header(name) in by_norm:
                out[role] = by_norm[norm_header(name)]
            else:
                raise SystemExit(f"--{role}-col {name!r} not in CSV headers: {headers}")
    return out


# ---------------------------------------------------------------- parsing
DATE_FORMATS = ("%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f",
                "%Y/%m/%d", "%m-%d-%Y", "%d-%b-%Y", "%b %d, %Y")


def parse_date(s):
    s = (s or "").strip()
    for f in DATE_FORMATS:
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def parse_amount(s):
    s = (s or "").strip().replace("$", "").replace(",", "").replace(" ", "")
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if neg else v


_PREFIXES = ("SQ", "TST", "PAYPAL", "SP", "PP")
_FAMILIES = ("AMAZON", "SOUTHWES", "DELTA", "UNITED", "AMERICAN AI", "HOME DEPOT", "LOWES", "WALMART", "TARGET",
             "UBER", "LYFT", "STAPLES", "OFFICE DEPOT", "HEB", "H-E-B", "COSTCO", "FEDEX", "UPS STORE", "MARRIOTT", "HILTON")


def norm_vendor(v):
    """collapse card-descriptor noise (store numbers, ref codes) so one merchant is one row."""
    v = re.sub(r"\s+", " ", (v or "").upper().replace("*", " ").replace("#", " #")).strip()
    for p in _FAMILIES:
        if v.startswith(p):
            return p
    toks = [t for t in v.split(" ") if t]
    if toks and toks[0] in _PREFIXES and len(toks) > 1:
        toks = toks[1:]
    toks = [t for t in toks if not t.startswith("#")]
    while len(toks) > 1 and any(ch.isdigit() for ch in toks[-1]):
        toks.pop()
    return " ".join(toks) or v


# ---------------------------------------------------------------- holidays
def _nth_weekday(y, m, wd, n):
    d = dt.date(y, m, 1)
    d += dt.timedelta((wd - d.weekday()) % 7)
    return d + dt.timedelta(7 * (n - 1))


def _last_weekday(y, m, wd):
    d = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(1)
    return d - dt.timedelta((d.weekday() - wd) % 7)


def federal_holidays(year):
    fixed = {"New Year's Day": dt.date(year, 1, 1), "Juneteenth": dt.date(year, 6, 19),
             "Independence Day": dt.date(year, 7, 4), "Veterans Day": dt.date(year, 11, 11),
             "Christmas Day": dt.date(year, 12, 25)}
    out = {}
    for name, d in fixed.items():
        out[d] = name
        if d.weekday() == 5:
            out[d - dt.timedelta(1)] = name + " (observed)"
        elif d.weekday() == 6:
            out[d + dt.timedelta(1)] = name + " (observed)"
    out[_nth_weekday(year, 1, 0, 3)] = "MLK Day"
    out[_nth_weekday(year, 2, 0, 3)] = "Presidents Day"
    out[_last_weekday(year, 5, 0)] = "Memorial Day"
    out[_nth_weekday(year, 9, 0, 1)] = "Labor Day"
    out[_nth_weekday(year, 10, 0, 2)] = "Columbus/Indigenous Peoples Day"
    out[_nth_weekday(year, 11, 3, 4)] = "Thanksgiving"
    return out


# ---------------------------------------------------------------- loading
def read_source(src):
    """CSV text from a path, an http(s) URL, or a .gz of either."""
    if re.match(r"^https?://", src):
        req = urllib.request.Request(src, headers={"User-Agent": "civic-spend-audit/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
    else:
        with open(os.path.expanduser(src), "rb") as f:
            raw = f.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return raw.decode("utf-8-sig", "replace")


class Purchase:
    __slots__ = ("amount", "vendor", "vendor_raw", "dept", "actor", "date", "lines")

    def __init__(self, amount, vendor, vendor_raw, dept, actor, date, lines=1):
        self.amount, self.vendor, self.vendor_raw, self.dept, self.actor, self.date, self.lines = \
            amount, vendor, vendor_raw, dept, actor, date, lines


def load(text, overrides=None):
    rd = csv.DictReader(io.StringIO(text))
    cols = detect_columns(rd.fieldnames or [], overrides)
    missing = [r for r in REQUIRED if r not in cols]
    if missing:
        raise SystemExit(f"could not detect columns for {missing}; pass --amount-col/--vendor-col/--date-col. headers={rd.fieldnames}")
    rows, bad = [], 0
    for r in rd:
        a, d = parse_amount(r.get(cols["amount"])), parse_date(r.get(cols["date"]))
        if a is None or d is None:
            bad += 1
            continue
        rows.append((r, a, d))
    return cols, rows, bad


def build_purchases(cols, rows):
    """collapse line items that share a transaction id into one purchase (a card swipe can be split across lines)."""
    g = collections.OrderedDict()
    for i, (r, a, d) in enumerate(rows):
        t = (r.get(cols["txn"]) or "").strip() if "txn" in cols else ""
        key = ("t", t) if t else ("r", i)
        vraw = (r.get(cols["vendor"]) or "").strip()
        dept = (r.get(cols["dept"]) or "").strip() if "dept" in cols else ""
        actor = (r.get(cols["actor"]) or "").strip() if "actor" in cols else ""
        if key in g:
            p = g[key]
            p.amount += a
            p.lines += 1
        else:
            g[key] = Purchase(a, norm_vendor(vraw), vraw, dept, actor, d)
    return list(g.values())


# ---------------------------------------------------------------- redaction
class Namer:
    """stable anonymous labels for individuals: staffer #1 is the biggest spender."""

    def __init__(self, purchases, redact):
        self.redact = redact
        tot = collections.Counter()
        for p in purchases:
            if p.actor:
                tot[p.actor] += max(p.amount, 0)
        self.rank = {a: i + 1 for i, (a, _) in enumerate(sorted(tot.items(), key=lambda kv: (-kv[1], hashlib.sha1(kv[0].encode()).hexdigest())))}

    def __call__(self, actor):
        if not actor:
            return ""
        return f"staffer #{self.rank[actor]}" if self.redact else actor


# ---------------------------------------------------------------- detectors
def money(x):
    return f"${x:,.0f}"


def active_weeks(purchases, frac=0.10):
    """ISO weeks carrying real volume (>= frac of the median week). open-data dumps often hold a few stragglers
    dated long before the main window; baselines must not be diluted by them."""
    w = collections.Counter(p.date.isocalendar()[:2] for p in purchases)
    if not w:
        return set()
    med = statistics.median(w.values())
    return {k for k, n in w.items() if n >= frac * med}


def detect_cliffs(purchases, thresholds):
    amts = [p.amount for p in purchases if p.amount > 0]

    def band(lo, hi, closed_hi=False):
        return sum(1 for a in amts if lo <= a < hi or (closed_hi and a == hi))

    out = []
    for T in thresholds:
        below, above = band(0.9 * T, T), band(T, 1.1 * T, True)
        ratio = below / above if above else None
        # placebo: same-width windows around non-threshold amounts -> what ratio does a smooth distribution give here?
        base = []
        for k in (0.6, 0.7, 0.8, 1.25, 1.4, 1.6):
            P = k * T
            b, a_ = band(0.9 * P, P), band(P, 1.1 * P, True)
            if a_:
                base.append(b / a_)
        baseline = statistics.median(base) if base else None
        z = (below - above) / math.sqrt(below + above) if below + above else 0.0
        out.append({"threshold": T, "below": below, "above": above, "ratio": ratio, "baseline_ratio": baseline,
                    "excess_vs_baseline": (ratio / baseline) if ratio and baseline else None, "z_below_vs_above": round(z, 2),
                    "exactly_at": sum(1 for a in amts if a == T), "just_under_99_100": sum(1 for a in amts if 0.97 * T <= a < T)})
    return out


def detect_splits(purchases, thresholds, window_days=7, min_frac=0.25):
    """same actor (else dept) + same vendor, purchases within window_days: each below T, together at/over T."""
    groups = collections.defaultdict(list)
    for p in purchases:
        if p.amount > 0:
            groups[(p.actor or p.dept, p.vendor)].append(p)
    clusters = []
    for (_, vendor), ps in groups.items():
        if len(ps) < 2:
            continue
        ps.sort(key=lambda p: p.date)
        i = 0
        while i < len(ps):
            j = i + 1
            while j < len(ps) and (ps[j].date - ps[i].date).days <= window_days:
                j += 1
            win = ps[i:j]
            hit = None
            if len(win) >= 2:
                mx, sm = max(p.amount for p in win), sum(p.amount for p in win)
                for T in sorted(thresholds, reverse=True):
                    if mx < T <= sm and all(p.amount >= min_frac * T for p in win):
                        hit = T
                        break
            if hit:
                clusters.append({"vendor": vendor, "threshold": hit, "n": len(win), "total": round(sm, 2), "largest": round(mx, 2),
                                 "first": win[0].date.isoformat(), "last": win[-1].date.isoformat(),
                                 "span_days": (win[-1].date - win[0].date).days, "dept": win[0].dept, "actor": win[0].actor,
                                 "amounts": [round(p.amount, 2) for p in win]})
                i = j
            else:
                i += 1
    clusters.sort(key=lambda c: -c["total"])
    return clusters


def detect_captive(purchases, min_spend=10000, min_txns=5):
    v = collections.defaultdict(lambda: {"spend": 0.0, "n": 0, "actors": collections.Counter(), "depts": collections.Counter()})
    for p in purchases:
        if p.amount <= 0:
            continue
        e = v[p.vendor]
        e["spend"] += p.amount
        e["n"] += 1
        e["actors"][p.actor or "(none)"] += 1
        e["depts"][p.dept or "(none)"] += 1
    eligible = {k: e for k, e in v.items() if e["spend"] >= min_spend and e["n"] >= min_txns}
    rows = []
    for k, e in eligible.items():
        rows.append({"vendor": k, "spend": round(e["spend"], 2), "n": e["n"], "n_actors": len(e["actors"]), "n_depts": len(e["depts"]),
                     "actor": next(iter(e["actors"])) if len(e["actors"]) == 1 else None,
                     "dept": next(iter(e["depts"])) if len(e["depts"]) == 1 else None,
                     "top_actor_share": round(e["actors"].most_common(1)[0][1] / e["n"], 3)})
    has_actor = any(p.actor for p in purchases)
    single_actor = sorted([r for r in rows if has_actor and r["n_actors"] == 1], key=lambda r: -r["spend"])
    single_dept = sorted([r for r in rows if r["n_depts"] == 1], key=lambda r: -r["spend"])
    return {"eligible_vendors": len(rows), "eligible_spend": round(sum(r["spend"] for r in rows), 2), "has_actor": has_actor,
            "single_actor": single_actor, "single_dept": single_dept}


def detect_calendar(purchases):
    pos = [p for p in purchases if p.amount > 0]
    years = {p.date.year for p in purchases} | {y + 1 for y in {p.date.year for p in purchases}} | {y - 1 for y in {p.date.year for p in purchases}}
    hol = {}
    for y in years:
        hol.update(federal_holidays(y))
    wk = [p for p in pos if p.date.weekday() >= 5]
    hd = [p for p in pos if p.date in hol and p.date.weekday() < 5]
    tot = sum(p.amount for p in pos) or 1.0
    res = {"purchases": len(pos), "weekend_n": len(wk), "weekend_spend": round(sum(p.amount for p in wk), 2),
           "weekend_share_n": len(wk) / len(pos) if pos else 0, "weekend_share_spend": sum(p.amount for p in wk) / tot,
           "holiday_n": len(hd), "holiday_spend": round(sum(p.amount for p in hd), 2),
           "holiday_names": sorted({hol[p.date] for p in hd}),
           "top_weekend": [], "top_holiday": []}

    def top(ps, k=8):
        return [{"date": p.date.isoformat(), "dow": p.date.strftime("%a"), "amount": round(p.amount, 2), "vendor": p.vendor,
                 "dept": p.dept, "actor": p.actor, "holiday": hol.get(p.date, "")} for p in sorted(ps, key=lambda p: -p.amount)[:k]]
    res["top_weekend"], res["top_holiday"] = top(wk), top(hd)
    act = active_weeks(purchases)
    wdays = collections.Counter(p.date for p in purchases if p.date.weekday() < 5 and p.date.isocalendar()[:2] in act)
    avg_wd = statistics.mean(wdays.values()) if wdays else 0
    hs = collections.defaultdict(lambda: [0, 0.0])
    for p in hd:
        hs[p.date][0] += 1
        hs[p.date][1] += p.amount
    res["avg_weekday_purchases"] = round(avg_wd, 1)
    res["holidays"] = [{"date": d.isoformat(), "name": hol[d], "n": v[0], "spend": round(v[1], 2),
                        "vs_avg_weekday": round(v[0] / avg_wd, 2) if avg_wd else None} for d, v in sorted(hs.items())]
    wd = collections.defaultdict(lambda: [0, 0.0])
    for p in wk:
        wd[p.dept or "(none)"][0] += 1
        wd[p.dept or "(none)"][1] += p.amount
    res["weekend_by_dept"] = sorted(([k, v[0], round(v[1], 2)] for k, v in wd.items()), key=lambda r: -r[2])[:8]
    return res


def detect_round(purchases, min_amount=500, step=100):
    ps = [p for p in purchases if p.amount >= min_amount]
    rnd = [p for p in ps if abs(p.amount / step - round(p.amount / step)) < 1e-9]
    by_v = collections.defaultdict(lambda: [0, 0, 0.0])
    for p in ps:
        e = by_v[p.vendor]
        e[0] += 1
        if p in rnd:
            e[1] += 1
            e[2] += p.amount
    top_v = sorted(([k, e[1], e[0], round(e[2], 2)] for k, e in by_v.items() if e[1] >= 3), key=lambda r: (-r[3]))[:8]
    by_d = collections.Counter(p.dept or "(none)" for p in rnd)
    cnt = collections.Counter(round(p.amount) for p in rnd)
    return {"min_amount": min_amount, "step": step, "eligible": len(ps), "round_n": len(rnd),
            "round_share": len(rnd) / len(ps) if ps else 0, "round_spend": round(sum(p.amount for p in rnd), 2),
            "top_vendors": top_v, "top_depts": by_d.most_common(5), "top_amounts": cnt.most_common(6)}


def detect_bursts(purchases, min_spend=10000, min_in_week=3, min_ratio=4.0, min_txns=6):
    """busiest 7-day window for a vendor vs its own average week across the dataset."""
    if not purchases:
        return []
    span_weeks = float(max(1, len(active_weeks(purchases))))
    by = collections.defaultdict(list)
    for p in purchases:
        if p.amount > 0:
            by[p.vendor].append(p)
    out = []
    for v, ps in by.items():
        tot = sum(p.amount for p in ps)
        if tot < min_spend or len(ps) < min_txns:
            continue
        ps.sort(key=lambda p: p.date)
        best = None
        j = 0
        run = 0.0
        for i, p in enumerate(ps):
            run += p.amount
            while (p.date - ps[j].date).days > 6:
                run -= ps[j].amount
                j += 1
            n = i - j + 1
            if n >= min_in_week and (best is None or run > best[0]):
                best = (run, n, ps[j].date, p.date, len({q.dept for q in ps[j:i + 1]}))
        if best:
            ratio = best[0] / (tot / span_weeks)
            if ratio >= min_ratio:
                out.append({"vendor": v, "week_spend": round(best[0], 2), "week_n": best[1], "start": best[2].isoformat(),
                            "end": best[3].isoformat(), "total": round(tot, 2), "ratio": round(ratio, 1),
                            "share_of_total": round(best[0] / tot, 3)})
    out.sort(key=lambda r: -r["week_spend"])
    return out


# ---------------------------------------------------------------- audit
def audit(purchases, meta, thresholds=DEFAULT_THRESHOLDS, redact=True, split_days=7):
    nm = Namer(purchases, redact)
    pos = [p for p in purchases if p.amount > 0]
    ds = [p.date for p in purchases]
    summary = {"purchases": len(purchases), "line_items": sum(p.lines for p in purchases), "positive_purchases": len(pos),
               "credits": len(purchases) - len(pos), "net_spend": round(sum(p.amount for p in purchases), 2),
               "gross_spend": round(sum(p.amount for p in pos), 2), "first_date": min(ds).isoformat() if ds else None,
               "last_date": max(ds).isoformat() if ds else None, "departments": len({p.dept for p in purchases if p.dept}),
               "vendors": len({p.vendor for p in purchases}), "individuals": len({p.actor for p in purchases if p.actor}),
               "redacted_individuals": redact}
    act = active_weeks(purchases)
    dense = [p.date for p in purchases if p.date.isocalendar()[:2] in act]
    summary["dense_first"], summary["dense_last"] = (min(dense).isoformat(), max(dense).isoformat()) if dense else (None, None)
    summary["outside_dense"] = len(purchases) - len(dense)
    cliffs = detect_cliffs(purchases, thresholds)
    splits = detect_splits(purchases, thresholds, split_days)
    captive = detect_captive(purchases)
    cal = detect_calendar(purchases)
    rnd = detect_round(purchases)
    bursts = detect_bursts(purchases)
    # redact individuals in every output structure
    for c in splits:
        c["actor"] = nm(c["actor"])
    for r in captive["single_actor"]:
        r["actor"] = nm(r["actor"])
    for lst in (cal["top_weekend"], cal["top_holiday"]):
        for r in lst:
            r["actor"] = nm(r["actor"])
    split_sum = {"clusters": len(splits), "dollars": round(sum(c["total"] for c in splits), 2),
                 "actors": len({c["actor"] for c in splits if c["actor"]}),
                 "same_day": sum(1 for c in splits if c["span_days"] == 0), "same_day_dollars": round(sum(c["total"] for c in splits if c["span_days"] == 0), 2),
                 "by_threshold": {str(T): sum(1 for c in splits if c["threshold"] == T) for T in thresholds}}
    return {"disclaimer": DISCLAIMER, "meta": meta, "summary": summary, "cliffs": cliffs, "splits": {"summary": split_sum, "top": splits[:15]},
            "captive": {**captive, "single_actor": captive["single_actor"][:15], "single_dept": captive["single_dept"][:15],
                        "n_single_actor": len(captive["single_actor"]), "n_single_dept": len(captive["single_dept"])},
            "calendar": cal, "round": rnd, "bursts": bursts[:10]}


# ---------------------------------------------------------------- terminal
class C:
    on = True

    @classmethod
    def c(cls, code, s):
        return f"\033[{code}m{s}\033[0m" if cls.on else str(s)


def h(s): return C.c("1;38;5;75", s)
def dim(s): return C.c("38;5;245", s)
def hot(s): return C.c("1;38;5;215", s)
def ok(s): return C.c("38;5;114", s)


def trunc(s, n):
    s = str(s)
    return s if len(s) <= n else s[:n - 1] + "\u2026"


def fmt_ratio(x):
    return "n/a" if x is None else f"{x:.2f}x"


def render_terminal(r):
    s, m = r["summary"], r["meta"]
    o = []
    o.append(h("\u2501" * 78))
    o.append(h(f" civic-spend-audit \u00b7 {m.get('name') or m.get('source')}"))
    o.append(dim(f" {DISCLAIMER}"))
    o.append(h("\u2501" * 78))
    o.append(f" {s['purchases']:,} purchases ({s['line_items']:,} line items) \u00b7 {s['dense_first']} \u2192 {s['dense_last']} \u00b7 "
             f"{hot(money(s['gross_spend']))} gross spend")
    o.append(dim(f" {s['departments']} departments \u00b7 {s['vendors']:,} vendors \u00b7 {s['individuals']:,} cardholders "
                 f"({'names redacted' if s['redacted_individuals'] else 'NAMES SHOWN'})"))
    o.append("")
    o.append(h("1 \u00b7 threshold cliffs & split purchases"))
    o.append(dim("   threshold   $0.9T..T   T..1.1T   ratio   typical   excess"))
    for c in r["cliffs"]:
        ex = c["excess_vs_baseline"]
        o.append(f"   {money(c['threshold']):>9}   {c['below']:>8}   {c['above']:>7}   {fmt_ratio(c['ratio']):>5}   {fmt_ratio(c['baseline_ratio']):>7}   "
                 + (hot(f"{ex:.2f}x") if ex and ex >= 1.5 else f"{ex:.2f}x" if ex else "n/a"))
    ss = r["splits"]["summary"]
    o.append(f"   {hot(str(ss['clusters']))} same-buyer, same-vendor clusters (\u22647d) where every charge is under a threshold but the sum crosses it "
             f"\u2014 {hot(money(ss['dollars']))} total")
    for c in r["splits"]["top"][:5]:
        o.append(f"     {money(c['total']):>8} over T={money(c['threshold'])}: {c['n']}\u00d7 at {trunc(c['vendor'], 24):<24} "
                 f"{c['first']}\u2192{c['last']}  {dim(trunc(c['actor'] or c['dept'], 22))}")
    o.append("")
    cp = r["captive"]
    o.append(h("2 \u00b7 captive vendors (\u2265$10k, \u22655 purchases, only one payer)"))
    o.append(f"   {hot(str(cp['n_single_actor']))} of {cp['eligible_vendors']} qualifying vendors are paid by exactly 1 cardholder; "
             f"{hot(str(cp['n_single_dept']))} by exactly 1 department")
    for v in cp["single_actor"][:5]:
        o.append(f"     {money(v['spend']):>8} {v['n']:>3}\u00d7 {trunc(v['vendor'], 28):<28} {dim(v['actor'] + ' \u00b7 ' + trunc(v['dept'] or 'several depts', 26))}")
    o.append("")
    ca, rd = r["calendar"], r["round"]
    o.append(h("3 \u00b7 weekend / holiday / round-dollar / bursts"))
    o.append(f"   weekend: {hot(str(ca['weekend_n']))} purchases ({ca['weekend_share_n']:.1%} of count), {money(ca['weekend_spend'])}")
    for hd in ca["holidays"][:3]:
        o.append(f"   holiday: {hd['name']} {hd['date']}: {hot(str(hd['n']))} purchases = {hd['vs_avg_weekday']}x a normal weekday, {money(hd['spend'])}")
    o.append(f"   round-dollar (\u2265${rd['min_amount']}, multiples of ${rd['step']}): {hot(str(rd['round_n']))} of {rd['eligible']:,} "
             f"({rd['round_share']:.1%}), {money(rd['round_spend'])}")
    for b in r["bursts"][:4]:
        o.append(f"   burst: {trunc(b['vendor'], 26):<26} {money(b['week_spend']):>8} in 7d ({b['week_n']} purchases, {b['ratio']}\u00d7 its avg week)")
    o.append("")
    o.append(ok(" every row above is a statistical pattern in public data, not an allegation. anomaly \u2260 fraud."))
    return "\n".join(o)


# ---------------------------------------------------------------- html
CSS = """
:root{--bg:#0b0f17;--p:#111826;--p2:#0e1420;--b:#1f2a3d;--t:#e6edf7;--m:#8a97ad;--a:#6ea8ff;--w:#ffb547;--g:#5fd39a}
*{box-sizing:border-box}html{scroll-behavior:smooth;color-scheme:dark}::-webkit-scrollbar{width:10px}::-webkit-scrollbar-track{background:#0b0f17}::-webkit-scrollbar-thumb{background:#1f2a3d;border-radius:5px}
body{margin:0;background:var(--bg);color:var(--t);font:16px/1.5 Inter,-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}
.side{position:fixed;inset:0 auto 0 0;width:220px;background:var(--p2);border-right:1px solid var(--b);padding:22px 16px}
.side b{display:block;font-size:15px;margin-bottom:18px}.side a{cursor:pointer;display:block;color:var(--m);text-decoration:none;padding:9px 12px;border-radius:8px;font-size:14px}
.side a:hover{background:var(--p);color:var(--t)}.side .tag{margin-top:22px;font-size:12px;color:var(--w);line-height:1.4}
main{margin-left:220px;padding:32px 40px 80px;max-width:1240px}
h1{font-size:30px;margin:0 0 6px}h2{font-size:22px;margin:44px 0 6px}.sub{color:var(--m);margin:0 0 18px}
.warn{background:#2a2110;border:1px solid #5a4415;color:var(--w);padding:12px 16px;border-radius:10px;margin:14px 0 22px;font-weight:600}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:14px 0}
.card{background:var(--p);border:1px solid var(--b);border-radius:12px;padding:14px 16px}.card .n{font-size:28px;font-weight:700}.card .n.sm{font-size:21px;line-height:1.5;padding:3px 0}.card .l{color:var(--m);font-size:13px}
table{width:100%;border-collapse:collapse;background:var(--p);border:1px solid var(--b);border-radius:12px;overflow:hidden;margin:10px 0}
th,td{padding:10px 14px;text-align:left;border-bottom:1px solid var(--b);font-size:15px}th{color:var(--m);font-weight:600;font-size:13px;background:var(--p2)}
tr:last-child td{border-bottom:0}td.r,th.r{text-align:right;font-variant-numeric:tabular-nums}.hot{color:var(--w);font-weight:700}.mut{color:var(--m)}
.bar{display:inline-block;height:8px;border-radius:4px;background:var(--a);vertical-align:middle;margin-left:8px}
.foot{margin-top:50px;color:var(--m);font-size:13px;border-top:1px solid var(--b);padding-top:16px}
@media(min-width:1500px){html{zoom:1.3}main{max-width:1400px}}
@media(max-width:820px){.side{display:none}main{margin:0;padding:18px 14px 60px}h1{font-size:24px}th,td{padding:8px 8px;font-size:13px}}
"""


def esc(x):
    return html.escape(str(x))


def table(head, rows, right=()):
    t = "<table><tr>" + "".join(f"<th class='{'r' if i in right else ''}'>{esc(c)}</th>" for i, c in enumerate(head)) + "</tr>"
    for r in rows:
        t += "<tr>" + "".join(f"<td class='{'r' if i in right else ''}'>{c if isinstance(c, Raw) else esc(c)}</td>" for i, c in enumerate(r)) + "</tr>"
    return t + "</table>"


class Raw(str):
    pass


def render_html(r):
    s, m, cp, ca, rd = r["summary"], r["meta"], r["captive"], r["calendar"], r["round"]
    card = lambda n, l, c="": f"<div class='card'><div class='n {c}'>{esc(n)}</div><div class='l'>{esc(l)}</div></div>"
    ss = r["splits"]["summary"]
    cl_rows = []
    for c in r["cliffs"]:
        ex = c["excess_vs_baseline"]
        cl_rows.append([money(c["threshold"]), c["below"], c["above"], fmt_ratio(c["ratio"]), fmt_ratio(c["baseline_ratio"]),
                        Raw(f"<span class='{'hot' if ex and ex >= 1.5 else ''}'>{fmt_ratio(ex)}</span>"), c["exactly_at"]])
    sp_rows = [[money(c["total"]), money(c["threshold"]), f"{c['n']}\u00d7 ({', '.join(money(a) for a in c['amounts'][:4])}{'\u2026' if c['n'] > 4 else ''})",
                c["vendor"], c["first"] if c["span_days"] == 0 else f"{c['first'][5:]}\u2192{c['last'][5:]}", c["actor"] or c["dept"]] for c in r["splits"]["top"][:10]]
    sa_rows = [[v["vendor"], money(v["spend"]), v["n"], v["actor"], v["dept"] or "several departments"] for v in cp["single_actor"][:10]]
    sd_rows = [[v["vendor"], money(v["spend"]), v["n"], v["n_actors"] if cp["has_actor"] else "\u2014", v["dept"]] for v in cp["single_dept"][:10]]
    wk_rows = [[x["date"] + " " + x["dow"], money(x["amount"]), x["vendor"], x["dept"], x["actor"]] for x in ca["top_weekend"][:8]]
    hd_rows = [[x["date"] + " " + x["dow"], x["holiday"], money(x["amount"]), x["vendor"], x["dept"]] for x in ca["top_holiday"][:5]]
    rv_rows = [[v[0], f"{v[1]} of {v[2]}", money(v[3])] for v in rd["top_vendors"][:8]]
    bu_rows = [[b["vendor"], money(b["week_spend"]), b["week_n"], f"{b['start']}\u2192{b['end']}", f"{b['ratio']}\u00d7", f"{b['share_of_total']:.0%}"] for b in r["bursts"][:8]]
    name = m.get("name") or m.get("source")
    out = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>civic-spend-audit \u00b7 {esc(name)}</title><style>{CSS}</style></head><body>
<nav class="side"><b>civic-spend-audit</b><a data-go="top">Overview</a><a data-go="cliffs">1 \u00b7 Threshold cliffs &amp; splits</a><a data-go="captive">2 \u00b7 Captive vendors</a>
<a data-go="calendar">3 \u00b7 Weekend, round-$, bursts</a><div class="tag">anomaly \u2260 fraud.<br>names redacted: {'yes' if s['redacted_individuals'] else 'NO'}</div></nav>
<main id="top"><h1>{esc(name)}</h1><p class="sub">{esc(m.get('source_url') or m.get('source') or '')}</p>
<div class="warn">{esc(DISCLAIMER)} Every row is a pattern worth a closer look, not an accusation. Ordinary explanations are common.</div>
<div class="cards">{card(f"{s['purchases']:,}", "purchases (" + f"{s['line_items']:,}" + " line items)")}{card(money(s['gross_spend']), "gross spend analyzed")}
{card(s['dense_first'] + " \u2192 " + s['dense_last'], "date range (" + str(s['outside_dense']) + " earlier stragglers excluded from baselines)", "sm")}{card(s['departments'], "departments")}{card(f"{s['vendors']:,}", "distinct vendors")}</div>
<h2 id="cliffs">1 \u00b7 Threshold cliffs &amp; split purchases</h2>
<p class="sub">Purchases just under an approval limit vs just over it. "typical" is the same ratio measured around non-threshold amounts, so a smooth distribution does not look suspicious by itself.</p>
{table(["Threshold", "$0.9T\u2013T", "T\u20131.1T", "Ratio", "Typical", "Excess", "Exactly T"], cl_rows, right=range(1, 7))}
<p><span class="hot">{ss['clusters']}</span> same-buyer, same-vendor clusters (\u2264 7 days) where each charge is under a threshold but the total crosses it: <span class="hot">{money(ss['dollars'])}</span> in total.</p>
{table(["Cluster total", "Crossed", "Charges", "Vendor", "Dates", "Buyer"], sp_rows, right=[0, 1])}
<h2 id="captive">2 \u00b7 Captive vendors</h2>
<p class="sub">Vendors with \u2265 $10k spend and \u2265 5 purchases that only one payer ever uses. {cp['n_single_actor']} of {cp['eligible_vendors']} qualifying vendors have a single cardholder; {cp['n_single_dept']} a single department. Often just a team's regular supplier.</p>
{table(["Vendor", "Spend", "Purchases", "Cardholder", "Department"], sa_rows, right=[1, 2]) if sa_rows else ""}
{table(["Vendor", "Spend", "Purchases", "Cardholders", "Department"], sd_rows, right=[1, 2, 3])}
<h2 id="calendar">3 \u00b7 Weekend, holiday, round-dollar &amp; bursts</h2>
<div class="cards">{card(f"{ca['weekend_n']:,} ({ca['weekend_share_n']:.1%})", "weekend purchases " + money(ca['weekend_spend']))}{card(f"{ca['holiday_n']:,}", "federal-holiday purchases " + money(ca['holiday_spend']) + (f" ({ca['holidays'][0]['name']}: {ca['holidays'][0]['vs_avg_weekday']}x a normal weekday)" if ca['holidays'] else ""))}
{card(f"{rd['round_n']:,} ({rd['round_share']:.1%})", f"round-dollar \u2265${rd['min_amount']}, multiples of ${rd['step']}")}</div>
{table(["Weekend purchase", "Amount", "Vendor", "Department", "Buyer"], wk_rows, right=[1])}
{table(["Holiday purchase", "Holiday", "Amount", "Vendor", "Department"], hd_rows, right=[2]) if hd_rows else ""}
{table(["Vendor", "Round-$ purchases", "Round-$ total"], rv_rows, right=[1, 2]) if rv_rows else ""}
{table(["Vendor", "Busiest 7 days", "Purchases", "Window", "vs avg week", "Share of total"], bu_rows, right=[1, 2, 4, 5]) if bu_rows else ""}
<div class="foot">{esc(DISCLAIMER)} Source: {esc(m.get('source_url') or m.get('source') or '')}. Generated by civic-spend-audit; individuals redacted: {'yes' if s['redacted_individuals'] else 'no'}.</div>
</main><script>document.querySelectorAll("[data-go]").forEach(function(a){{a.addEventListener("click",function(){{document.getElementById(a.dataset.go).scrollIntoView({{behavior:"smooth"}})}})}})</script></body></html>"""
    return out


# ---------------------------------------------------------------- cli
def main(argv=None):
    ap = argparse.ArgumentParser(description="statistical anomaly audit for public spending CSVs (anomaly != fraud)")
    ap.add_argument("source", help="CSV path or http(s) URL")
    for role in CANDIDATES:
        ap.add_argument(f"--{role}-col", help=f"override detected {role} column")
    ap.add_argument("--redact-individuals", action=argparse.BooleanOptionalAction, default=True, help="replace cardholder names with 'staffer #N' (default on)")
    ap.add_argument("--thresholds", default=",".join(map(str, DEFAULT_THRESHOLDS)), help="comma-separated approval thresholds")
    ap.add_argument("--split-days", type=int, default=7)
    ap.add_argument("--name", help="dataset name to show in reports")
    ap.add_argument("--source-url", help="public dataset URL to show in reports")
    ap.add_argument("--json", nargs="?", const="-", help="write JSON (path, or - for stdout)")
    ap.add_argument("--html", help="write self-contained HTML report to this path")
    ap.add_argument("--no-color", action="store_true")
    a = ap.parse_args(argv)
    C.on = sys.stdout.isatty() and not a.no_color and "NO_COLOR" not in os.environ
    over = {role: getattr(a, f"{role}_col") for role in CANDIDATES}
    cols, rows, bad = load(read_source(a.source), over)
    purchases = build_purchases(cols, rows)
    meta = {"source": a.source if not a.source.startswith("http") else a.source, "name": a.name, "source_url": a.source_url or (a.source if a.source.startswith("http") else None),
            "columns": cols, "unparseable_rows": bad, "thresholds": a.thresholds}
    res = audit(purchases, meta, tuple(float(x) if "." in x else int(x) for x in a.thresholds.split(",")), a.redact_individuals, a.split_days)
    if a.json == "-":
        print(json.dumps(res, indent=1))
    else:
        print(render_terminal(res))
        if a.json:
            open(a.json, "w").write(json.dumps(res, indent=1))
    if a.html:
        open(a.html, "w", encoding="utf-8").write(render_html(res))
        print(dim(f" html report: {a.html}"), file=sys.stderr if a.json == "-" else sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
