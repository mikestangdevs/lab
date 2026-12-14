"""Streaming, ANSI-aware secret redactor for terminal output.

Feed it raw terminal output (text decoded from the pty) chunk by chunk. It:
  * parses ANSI escape sequences and runs detectors over the *visible* text only,
    so a key interleaved with color codes (SGR) still matches;
  * keeps the last few hundred visible characters as context, so a key whose
    prefix was emitted in an earlier chunk still gets its tail masked;
  * holds back a trailing run of token characters until the next chunk (or an
    idle flush), so a key split across reads is masked as a whole;
  * replaces every matched visible character with a same-width block, so a TUI's
    layout does not shift. Home paths become "~" padded with spaces after the
    path, which keeps the line width identical.
"""
from __future__ import annotations

import hashlib
import os
import re
import socket
import string
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

BLOCK = "\u2588"
SEP = -1  # virtual separator in the visible stream (cursor moves, erase, OSC)

TEXT_RE = re.compile(r"[^\x00-\x08\x0b\x0c\x0e-\x1f\x7f]+")
ESC_RE = re.compile(
    r"\x1b\[[0-?]*[ -/]*[@-~]"            # CSI
    r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"   # OSC (terminated by BEL or ST)
    r"|\x1b[P^_][^\x1b]*\x1b\\"            # DCS / PM / APC
    r"|\x1b[ -/]+[0-~]"                    # nF (charset selection etc.)
    r"|\x1b[@-OQ-Z\\\x60-~]"               # Fe / Fp / Fs (not [ ] P ^ _)
)
TOKEN_CHARS = frozenset(string.ascii_letters + string.digits + "-_./+=:@~%")
HOLD_MAX = 512
CTX_MAX = 384

B = r"(?<![A-Za-z0-9_])"  # left boundary for key prefixes

PATTERNS: list[tuple[str, re.Pattern, int]] = [
    ("anthropic", re.compile(B + r"sk-ant-[A-Za-z0-9_\-]{8,}"), 0),
    ("openai", re.compile(B + r"sk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_\-]{16,}"), 0),
    ("stripe", re.compile(B + r"(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{10,}"), 0),
    ("github", re.compile(B + r"gh[pousr]_[A-Za-z0-9]{20,}"), 0),
    ("github_pat", re.compile(B + r"github_pat_[A-Za-z0-9_]{20,}"), 0),
    ("xai", re.compile(B + r"xai-[A-Za-z0-9_\-]{16,}"), 0),
    ("aws", re.compile(B + r"(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Z])"), 0),
    ("google", re.compile(B + r"AIza[0-9A-Za-z_\-]{30,}"), 0),
    ("slack", re.compile(B + r"xox[abprs]-[A-Za-z0-9\-]{10,}"), 0),
    ("jwt", re.compile(B + r"eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"), 0),
    ("bearer", re.compile(r"(?i:bearer)[ \t]+([A-Za-z0-9._~+/=\-]{12,})"), 1),
    ("email", re.compile(r"(?<![A-Za-z0-9._%+\-])[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}"), 0),
    ("ipv4", re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d]|\.\d)"), 0),
]
HOME_RE = re.compile(r"(?<![\w.\-/~])(?:/home|/Users)/[A-Za-z0-9._\-]+|(?<![\w.\-/~])/root(?=/|\b)")
PATH_END = frozenset(" \t\r\n'\"\x60()[]{}<>,;|&")

NONSECRET_KEY = re.compile(r"(URL|HOST|PORT|ENV|MODE|DEBUG|LOG|REGION|NAME|PATH|DIR)$", re.I)
SECRET_KEY = re.compile(r"(KEY|TOKEN|SECRET|PASS|PWD|AUTH|CRED|PRIVATE|SESSION|COOKIE)", re.I)


def parse_env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return out
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
        elif " #" in v:
            v = v.split(" #", 1)[0].rstrip()
        out[k] = v
    return out


def env_literals(cwd: Path) -> list[str]:
    """Literal values from .env* files in cwd that look like secrets."""
    vals: set[str] = set()
    for p in sorted(Path(cwd).glob(".env*")):
        if not p.is_file() or p.name.endswith((".example", ".sample", ".template")):
            continue
        for k, v in parse_env_file(p).items():
            if len(v) < 8 or v.lower() in ("true", "false", "null", "none"):
                continue
            if NONSECRET_KEY.search(k) and not SECRET_KEY.search(k):
                continue
            vals.add(v)
    return sorted(vals, key=len, reverse=True)


def _width(ch: str) -> int:
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


@dataclass
class Redactor:
    literals: list[str] = field(default_factory=list)
    redact_loopback: bool = False
    redact_home: bool = True
    extra_patterns: list[tuple[str, re.Pattern, int]] = field(default_factory=list)
    pending: str = ""
    ctx: str = ""
    seen: dict[str, set] = field(default_factory=dict)  # kind -> hashes of distinct secrets masked
    hits: int = 0

    @classmethod
    def for_cwd(cls, cwd: str | os.PathLike = ".", **kw) -> "Redactor":
        lits = env_literals(Path(cwd))
        user = os.environ.get("USER") or os.environ.get("LOGNAME") or ""
        if len(user) >= 3:
            lits.append(user)
        host = socket.gethostname().split(".")[0]
        if len(host) >= 4:
            lits.append(host)
        return cls(literals=sorted(set(lits), key=len, reverse=True), **kw)

    # ---- public API -------------------------------------------------------
    def feed(self, text: str) -> str:
        self.pending += text
        return self._process(final=False)

    def flush(self) -> str:
        return self._process(final=True)

    def has_pending(self) -> bool:
        return bool(self.pending)

    def reset_context(self) -> None:
        self.ctx = ""

    @property
    def distinct(self) -> int:
        # distinct secret values (one key matched by two detectors counts once)
        return len(set().union(*self.seen.values())) if self.seen else 0

    # ---- internals --------------------------------------------------------
    def _scan(self, s: str, final: bool):
        vis: list[int] = []
        i, n, cut = 0, len(s), len(s)
        while i < n:
            m = TEXT_RE.match(s, i)
            if m:
                vis.extend(range(m.start(), m.end()))
                i = m.end()
                continue
            if s[i] == "\x1b":
                m = ESC_RE.match(s, i)
                if m:
                    seq = m.group(0)
                    # SGR (colors) does not break a token; cursor moves / erases / OSC do.
                    if not (seq.startswith("\x1b[") and seq.endswith("m")):
                        vis.append(SEP)
                    i = m.end()
                    continue
                if not final and n - i < 4096:
                    cut = i
                    break
            i += 1
        return vis, cut

    def _process(self, final: bool) -> str:
        s = self.pending
        if not s:
            return ""
        vis, cut = self._scan(s, final)
        if not final:
            # hold back a trailing run of token chars (it may continue next chunk)
            k = len(vis) - 1
            while k >= 0 and vis[k] == SEP:
                k -= 1
            run = 0
            while k >= 0 and vis[k] != SEP and s[vis[k]] in TOKEN_CHARS and run <= HOLD_MAX:
                k -= 1
                run += 1
            if run and run <= HOLD_MAX:
                first = vis[k + 1]
                cut = min(cut, first)
        vis = [j for j in vis if j == SEP or j < cut]
        # drop trailing separators that belong to sequences after the cut is fine (they carry no chars)
        new_text = "".join("\n" if j == SEP else s[j] for j in vis)
        full = self.ctx + new_text
        off = len(self.ctx)
        mask = [False] * len(new_text)
        home_spans: list[tuple[int, int, int]] = []

        def mark(a: int, b: int, kind: str, value: str) -> None:
            if b <= off:
                return
            for x in range(max(a, off), b):
                mask[x - off] = True
            self.seen.setdefault(kind, set()).add(hashlib.sha256(value.encode()).hexdigest()[:16])
            self.hits += 1

        for kind, rx, grp in PATTERNS + self.extra_patterns:
            for m in rx.finditer(full):
                if kind == "ipv4" and not self.redact_loopback and (m.group(0).startswith("127.") or m.group(0) == "0.0.0.0"):
                    continue
                mark(m.start(grp), m.end(grp), kind, m.group(grp))
        for lit in self.literals:
            start = 0
            while True:
                j = full.find(lit, start)
                if j < 0:
                    break
                mark(j, j + len(lit), "literal", lit)
                start = j + 1
        # fragments of known long literals (TUI diff renderers can repaint part of a line)
        long_lits = [l for l in self.literals if len(l) >= 12]
        if long_lits:
            for m in re.finditer(r"[A-Za-z0-9_\-+/=.]{6,}", full):
                if m.end() <= off:
                    continue
                frag = m.group(0)
                hit = next((l for l in long_lits if frag in l), None)
                if hit:
                    mark(m.start(), m.end(), "literal", hit)
                    continue
                for l in long_lits:
                    for L in range(min(len(l) - 1, len(frag)), 5, -1):
                        if frag.startswith(l[-L:]):
                            mark(m.start(), m.start() + L, "literal", l)
                            break
                        if frag.endswith(l[:L]):
                            mark(m.end() - L, m.end(), "literal", l)
                            break
        if self.redact_home:
            for m in HOME_RE.finditer(full):
                if m.start() < off:
                    continue
                e = m.end()
                while e < len(full) and full[e] not in PATH_END:
                    e += 1
                home_spans.append((m.start() - off, m.end() - off, e - off))

        out = list(s[:cut])
        for idx, j in enumerate(vis):
            if j != SEP and mask[idx]:
                out[j] = BLOCK * _width(s[j])
        for a, b, pe in home_spans:
            if any(mask[a:b]):
                continue
            raws = [vis[x] for x in range(a, b) if vis[x] != SEP]
            path_raws = [vis[x] for x in range(a, pe) if vis[x] != SEP]
            if not raws:
                continue
            out[raws[0]] = "~"
            for r in raws[1:]:
                out[r] = ""
            out[path_raws[-1]] = out[path_raws[-1]] + " " * (len(raws) - 1)
        self.ctx = full[-CTX_MAX:]
        self.pending = s[cut:]
        return "".join(out)


def redact_text(text: str, redactor: Redactor | None = None) -> str:
    r = redactor or Redactor()
    return r.feed(text) + r.flush()
