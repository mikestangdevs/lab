#!/usr/bin/env python3
"""buzzcheck: how much of this repo is buzzwords, and how much is actual checks?

usage: buzzcheck <path-or-git-url> [--png out.png] [--svg out.svg] [--json] [--width 92] [--exclude GLOB]
"""
import argparse, os, re, subprocess, sys, tempfile, shutil, json
from pathlib import Path

from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

SKIP_DIRS = {"node_modules", ".git", "vendor", "third_party", "third-party", ".venv", "venv",
             "dist", "build", "site-packages", "__pycache__", ".tox", "target"}

# (label, regex). case-insensitive, word boundaries. negative lookarounds kill
# the obvious non-buzz uses (test harness, end-to-end tests, docker swarm).
BUZZ = [
    ("software factory", r"\bsoftware[\s-]+factor(?:y|ies)\b"),
    ("agentic",          r"\bagentic\b"),
    ("harness",          r"(?<!test )(?<!testing )\bharness(?:es)?\b(?![\s-]+(?:tests?|testing)\b)"),
    ("autonomous",       r"\bautonomous(?:ly)?\b"),
    ("swarm",            r"(?<!docker )\bswarms?\b"),
    ("orchestrat*",      r"\borchestrat\w*"),
    ("self-improving",   r"\bself[\s-]improving\b"),
    ("self-healing",     r"\bself[\s-]healing\b"),
    ("AI-native",        r"\bai[\s-]native\b"),
    ("AI-first",         r"\bai[\s-]first\b"),
    ("AI-powered",       r"\bai[\s-]powered\b"),
    ("10x",              r"(?<![\w.])10x\b"),
    ("multi-agent",      r"\bmulti[\s-]?agents?\b"),
    ("autopilot",        r"\bauto[\s-]?pilot\b"),
    ("agents that ship", r"\bagents?\s+that\s+ships?\b"),
    ("end-to-end",       r"\bend[\s-]to[\s-]end\b(?![\s-]+(?:tests?|testing|specs?)\b)"),
    ("paradigm",         r"\bparadigm(?:s|[\s-]shift\w*)?\b"),
    ("revolutionary",    r"\brevolution(?:ary|ize|izes|izing|ise|ising)\b"),
    ("game-changer",     r"\bgame[\s-]chang(?:er|ing)\b"),
    ("supercharge",      r"\bsupercharg\w*"),
    ("next-gen",         r"\bnext[\s-]gen(?:eration)?\b"),
    ("seamless",         r"\bseamless(?:ly)?\b"),
    ("cutting-edge",     r"\bcutting[\s-]edge\b"),
    ("autonomy",         r"\bautonomy\b"),
    ("vibe coding",      r"\bvibe[\s-]cod\w*"),
]
BUZZ_RE = [(l, re.compile(p, re.I)) for l, p in BUZZ]

def walk(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".") or d in (".github",)]
        for f in fns:
            yield Path(dp) / f

def read(p, limit=2_000_000):
    try:
        if p.stat().st_size > limit:
            return ""
        return p.read_text(errors="ignore")
    except Exception:
        return ""

# ---------------- buzz ----------------
def scan_buzz(root, files):
    hits = {l: 0 for l, _ in BUZZ}
    examples = {l: [] for l, _ in BUZZ}
    # changelogs repeat feature names release after release; they're not the pitch
    mds = [p for p in files if p.suffix.lower() in (".md", ".mdx")
           and not re.match(r"^(changelog|history|changes|releases?|news)([-_.].*)?\.mdx?$", p.name, re.I)]
    for p in mds:
        in_code = False
        for line in read(p).splitlines():
            if line.lstrip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for l, rx in BUZZ_RE:
                n = len(rx.findall(line))
                if n:
                    hits[l] += n
                    if len(examples[l]) < 2:
                        examples[l].append((str(p.relative_to(root)), line.strip()))
    return {l: n for l, n in hits.items() if n}, examples, len(mds)

# ---------------- checks ----------------
TEST_FILE = re.compile(
    r"(^test_.*\.py$|.*_test\.py$|.*\.(test|spec)\.[cm]?[jt]sx?$|.*_test\.go$|.*Tests?\.(java|kt|cs)$|.*_spec\.rb$|.*_test\.rb$|.*\.test\.ts$)")
# strict: these must look like a command or action actually running the check,
# not just the word "test" somewhere (release jobs, artifact paths, if: conditions).
_PM = r"(?:npm|pnpm|yarn|bun|npx|pnpx|make|just|task|uv run|poetry run|hatch run|nox -s|tox -e)\s+(?:run\s+)?"
LINT_KW = re.compile(r"(\bruff\b|\beslint\b|\bflake8\b|\bclippy\b|golangci|\bbiome\s+(check|lint|ci)\b|pre-commit|\bpylint\b|\brubocop\b|"
                     r"prettier\s+(--check|-c)\b|black\s+--check|\bfmt\s+(--\s+)?--check|\bgofmt\b|\bstaticcheck\b|\bshellcheck\b|\bmarkdownlint\b|"
                     + _PM + r"[\w:-]*lint[\w:-]*)", re.I)
TEST_KW = re.compile(r"(\bpytest\b|\bjest\b|\bvitest\b|\bmocha\b|\bgo\s+test\b|\bcargo\s+(test|nextest)\b|\bplaywright\s+test\b|"
                     r"\bunittest\b|\brspec\b|\bctest\b|\bgradlew?\s+\S*test|\bmvn\s+\S*\s*(test|verify)\b|\bdotnet\s+test\b|"
                     r"\btox\b(?![-.])(?![\s\S]{0,80}?-e\s+(docs?|docset|lint|build|pre-commit|changelog)\b)|\bnode\s+--test\b|\bbun\s+test\b|" + _PM + r"[\w:-]*test[\w:-]*)", re.I)
TYPE_KW = re.compile(r"(\bmypy\b|\bpyright\b|\bbasedpyright\b|\b(vue-)?tsc\b|\bty\s+check\b|typecheck\w*|type-check\w*|check-types|types?:check)", re.I)
NAME_KW = {"lint": re.compile(r"\blint", re.I), "test": re.compile(r"\btests?\b(?![.-]?pypi)", re.I),
           "types": re.compile(r"\b(typecheck|type[- ]check|types|mypy|pyright|tsc)\b", re.I)}

def section(text, name):
    return re.search(r"^\[" + re.escape(name) + r"[\].]", text, re.M) is not None

def ci_jobs(path):
    """tiny no-yaml-lib parser: find top-level jobs: then each job key + its block."""
    lines = read(path).splitlines()
    jobs, i = [], 0
    while i < len(lines) and not re.match(r"^jobs:\s*$", lines[i]):
        i += 1
    i += 1
    indent, cur, block = None, None, []
    for line in lines[i:]:
        if line and not line[0].isspace() and not line.startswith("#"):
            break
        m = re.match(r"^(\s+)([\w.-]+):\s*(#.*)?$", line)
        if m and (indent is None or len(m.group(1)) == indent):
            indent = len(m.group(1))
            if cur:
                jobs.append((cur, "\n".join(block)))
            cur, block = m.group(2), []
        elif cur:
            block.append(line)
    if cur:
        jobs.append((cur, "\n".join(block)))
    out = []
    for name, body in jobs:
        nm = re.search(r"^\s+name:\s*(.+)$", body, re.M)
        label = nm.group(1).strip().strip("'\"") if nm else name
        label = re.sub(r"\s*\(?\$\{\{.*?\}\}\)?", "", label).strip(" -/") or name
        # drop display names and conditions; keep run:/uses:/with: content
        cmds = "\n".join(l for l in body.splitlines()
                         if not re.match(r"^\s*(-\s*)?(name|if|needs|runs-on|environment|timeout-minutes):", l)
                         and not l.lstrip().startswith("#"))
        kinds = [k for k, rx in (("lint", LINT_KW), ("test", TEST_KW), ("types", TYPE_KW))
                 if rx.search(cmds) or NAME_KW[k].search(name + " " + label)]
        out.append((label[:40], kinds))
    return out

def scan_checks(root, files):
    rel = lambda p: str(p.relative_to(root))
    names = {}
    for p in files:
        names.setdefault(p.name, []).append(p)
    top = lambda n: (root / n).exists()
    pyproject = read(root / "pyproject.toml")
    setupcfg = read(root / "setup.cfg")
    toxini = read(root / "tox.ini")
    cargo = read(root / "Cargo.toml")
    pkg = read(root / "package.json")

    lint = []
    for p in files:
        n = p.name
        if re.match(r"^(\.eslintrc(\.\w+)?|eslint\.config\.[cm]?[jt]s)$", n): lint.append(("eslint", rel(p)))
        elif n in ("biome.json", "biome.jsonc"): lint.append(("biome", rel(p)))
        elif n in ("ruff.toml", ".ruff.toml"): lint.append(("ruff", rel(p)))
        elif n == ".flake8": lint.append(("flake8", rel(p)))
        elif re.match(r"^\.golangci\.(ya?ml|toml|json)$", n): lint.append(("golangci-lint", rel(p)))
        elif n in ("clippy.toml", ".clippy.toml"): lint.append(("clippy", rel(p)))
        elif n in (".pylintrc", "pylintrc"): lint.append(("pylint", rel(p)))
        elif n == ".rubocop.yml": lint.append(("rubocop", rel(p)))
    if section(pyproject, "tool.ruff"): lint.append(("ruff", "pyproject.toml [tool.ruff]"))
    if section(pyproject, "tool.pylint"): lint.append(("pylint", "pyproject.toml [tool.pylint]"))
    if section(setupcfg, "flake8"): lint.append(("flake8", "setup.cfg [flake8]"))
    if section(toxini, "flake8"): lint.append(("flake8", "tox.ini [flake8]"))
    if re.search(r"^\[(workspace\.)?lints\.clippy\]", cargo, re.M): lint.append(("clippy", "Cargo.toml [lints.clippy]"))
    if '"eslintConfig"' in pkg: lint.append(("eslint", "package.json eslintConfig"))
    # dedupe by tool, keep first location, note extra count
    lint = dedupe(lint)

    types = []
    for p in files:
        if re.match(r"^tsconfig.*\.json$", p.name) and re.search(r'"strict"\s*:\s*true', read(p)):
            types.append(("tsc --strict", rel(p)))
        elif p.name in ("mypy.ini", ".mypy.ini"): types.append(("mypy", rel(p)))
        elif p.name == "pyrightconfig.json": types.append(("pyright", rel(p)))
    if section(pyproject, "tool.mypy"): types.append(("mypy", "pyproject.toml [tool.mypy]"))
    if section(pyproject, "tool.pyright"): types.append(("pyright", "pyproject.toml [tool.pyright]"))
    if section(setupcfg, "mypy"): types.append(("mypy", "setup.cfg [mypy]"))
    types = dedupe(types)

    tests = [p for p in files if TEST_FILE.match(p.name)
             or ("__tests__" in p.parts and p.suffix in (".js", ".ts", ".jsx", ".tsx"))
             or (p.suffix == ".rs" and "tests" in p.relative_to(root).parts)]

    precommit = [rel(p) for p in files if p.name in (".pre-commit-config.yaml", ".pre-commit-config.yml")]
    hooks = 0
    for p in precommit:
        hooks += len(re.findall(r"^\s*-\s*id:\s*\S+", read(root / p), re.M))
    husky = (root / ".husky").is_dir()

    wf_dir = root / ".github" / "workflows"
    ci = []
    if wf_dir.is_dir():
        for wf in sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))):
            for label, kinds in ci_jobs(wf):
                ci.append((wf.name, label, kinds))
    other_ci = [n for n in (".gitlab-ci.yml", ".circleci/config.yml", "azure-pipelines.yml", ".travis.yml") if top(n)]
    return dict(lint=lint, types=types, tests=tests, precommit=precommit, hooks=hooks, husky=husky,
                ci=ci, other_ci=other_ci)

def dedupe(items):
    seen, out = {}, []
    for tool, where in items:
        if tool in seen:
            seen[tool][2] += 1
        else:
            seen[tool] = [tool, where, 1]
            out.append(seen[tool])
    return [(t, w if n == 1 else f"{w} (+{n-1} more)") for t, w, n in out]

# ---------------- verdict ----------------
def count_checks(c):
    gating = [j for j in c["ci"] if j[2]]
    n = len(c["lint"]) + len(c["types"]) + (1 if c["tests"] else 0) + len(gating) \
        + (1 if c["precommit"] or c["husky"] else 0)
    return n, gating

def verdict(b, k):
    if b == 0 and k == 0: return "no buzz, no checks. a readme and a prayer.", "yellow"
    if b == 0: return "boring. probably works.", "green"
    if k == 0 and b >= 10: return "software factory detected (no machines inside)", "bold red"
    if k == 0: return "all vibes, zero verification.", "red"
    r = b / k
    if r < 0.5: return "mostly machinery, a little marketing.", "green"
    if r <= 1: return "talks a bit, but the checks back it up.", "green"
    if r <= 3: return "a brochure with a test suite stapled on.", "yellow"
    if r <= 10: return "more press release than pipeline.", "red"
    return "the factory mostly produces buzzwords.", "bold red"

# ---------------- render ----------------
def clip(s, n):
    s = re.sub(r"\s+", " ", s)
    return s if len(s) <= n else s[: n - 1] + "…"

def render(name, sha, root, hits, examples, nmd, c, width, note=""):
    b = sum(hits.values())
    k, gating = count_checks(c)
    ratio = "∞" if k == 0 and b else ("0" if b == 0 else f"{b / k:.1f}")
    vtext, vstyle = verdict(b, k)
    vcol = vstyle.split()[-1]

    # buzz table
    bt = Table(box=None, show_header=False, pad_edge=False, expand=True, padding=(0, 1))
    bt.add_column(justify="right", style="bold magenta", width=4, no_wrap=True)
    bt.add_column(style="bold", width=17, no_wrap=True)
    bt.add_column(style="grey62", ratio=1, no_wrap=True, overflow="ellipsis")
    top = sorted(hits.items(), key=lambda kv: -kv[1])
    ex_room = width - 30
    for i, (term, n) in enumerate(top[:7]):
        ex = examples[term][0][1] if examples[term] else ""
        # center the example on the match so the buzzword is visible
        m = dict(BUZZ_RE)[term].search(ex)
        if m and m.start() > ex_room // 3:
            ex = "…" + ex[m.start() - ex_room // 3:]
        t = Text(clip(ex, ex_room) if i < 4 else "")
        t.highlight_regex(dict(BUZZ_RE)[term].pattern, "bold yellow")
        t.stylize("italic")
        bt.add_row(str(n), term, Text('"') + t + Text('"') if i < 4 and ex else "")
    if len(top) > 7:
        bt.add_row(Text(str(sum(n for _, n in top[7:])), style="magenta"), Text(f"+{len(top) - 7} more terms", style="grey50"),
                   Text(", ".join(t for t, _ in top[7:]), style="grey50"))
    if not top:
        bt.add_row("", Text("none. not one. suspicious.", style="green"), "")

    # checks
    ct = Table(box=None, show_header=False, pad_edge=False, expand=True, padding=(0, 1))
    ct.add_column(width=2, no_wrap=True)
    ct.add_column(style="bold", width=11, no_wrap=True)
    ct.add_column(ratio=1, no_wrap=True, overflow="ellipsis")
    ok, no = Text("✓", style="bold green"), Text("✗", style="bold red")
    def row(has, label, detail):
        ct.add_row(ok if has else no, label, Text(detail, style="grey70" if has else "grey50"))
    row(bool(c["lint"]), "lint", ", ".join(t for t, _ in c["lint"]) or "no linter config")
    row(bool(c["types"]), "types", ", ".join(t for t, _ in c["types"]) or "no strict type checking")
    row(bool(c["tests"]), "tests", f"{len(c['tests'])} test files" if c["tests"] else "0 test files")
    if gating:
        kinds = sorted({x for j in gating for x in j[2]})
        names = ", ".join(dict.fromkeys(j[1] for j in gating))
        row(True, "ci gates", f"{len(gating)} jobs ({'/'.join(kinds)}): {names}")
    else:
        extra = f" ({len(c['ci'])} jobs, none lint/test/type)" if c["ci"] else ""
        row(False, "ci gates", ("no CI workflows" if not c["ci"] else "nothing gating") + extra
            + (f"; also {', '.join(c['other_ci'])}" if c["other_ci"] else ""))
    hk = c["precommit"] or c["husky"]
    row(bool(hk), "pre-commit", " + ".join(x for x in ((f"{c['hooks']} pre-commit hooks" if c["precommit"] else ""), ("husky" if c["husky"] else "")) if x) if hk else "none")

    # score line
    score = Table(box=None, show_header=False, expand=True, padding=(0, 2))
    for _ in range(3):
        score.add_column(justify="center", ratio=1)
    score.add_row(Text(str(b), style="bold magenta"), Text(str(k), style="bold cyan"), Text(ratio, style="bold " + ("red" if ratio == "∞" else "white")))
    score.add_row(Text("buzzwords", style="grey62"), Text("real checks", style="grey62"), Text("buzz : checks", style="grey62"))

    hdr = lambda s: Text(s, style="bold grey85")
    extra = [Text(note, style="grey50 italic")] if note else []
    body = Group(*extra,
        hdr(f"BUZZWORDS  ({nmd} markdown files scanned)"), bt, Text(""),
        hdr("CHECKS THAT ACTUALLY EXIST"), ct, Text(""),
        Panel(score, box=box.ROUNDED, border_style="grey35", padding=(0, 0)),
        Panel(Text.assemble(("verdict: ", "grey70"), (vtext, "bold " + vcol), justify="center"),
              box=box.HEAVY, border_style=vcol),
    )
    title = Text.assemble(("buzzcheck ", "bold yellow"), (name, "bold white"), (f" @ {sha}" if sha else "", "grey50"))
    return Panel(body, title=title, title_align="left", subtitle=Text("is it a software factory, or software?", style="grey50 italic"),
                 subtitle_align="right", box=box.ROUNDED, border_style="yellow", padding=(1, 2), width=width), \
        dict(buzz=b, checks=k, ratio=ratio, verdict=vtext, hits=hits, tests=len(c["tests"]),
             lint=[t for t, _ in c["lint"]], types=[t for t, _ in c["types"]],
             ci_gates=[f"{w}:{l}:{'/'.join(x)}" for w, l, x in gating], precommit=c["precommit"], husky=c["husky"])

# ---------------- png ----------------
def svg_to_png(svg_path, png_path, scale=2):
    svg = Path(svg_path).read_text()
    m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg)
    w, h = float(m.group(1)), float(m.group(2))
    html = Path(png_path).with_suffix(".html")
    html.write_text(f"<html><body style='margin:0;background:#0d1117'>{svg}</body></html>")
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    f"--force-device-scale-factor={scale}", f"--window-size={int(w)},{int(h)}",
                    f"--screenshot={png_path}", f"file://{html.resolve()}"],
                   check=True, capture_output=True, timeout=60)
    html.unlink()

def main():
    ap = argparse.ArgumentParser(prog="buzzcheck", description="buzzwords vs. checks that actually exist")
    ap.add_argument("target", help="local path or git url")
    ap.add_argument("--png"); ap.add_argument("--svg"); ap.add_argument("--json", action="store_true")
    ap.add_argument("--width", type=int, default=92)
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                    help="skip paths matching GLOB (relative to repo root), e.g. 'fixtures/*'")
    a = ap.parse_args()

    tmp, sha = None, ""
    if re.match(r"^(https?://|git@)", a.target):
        tmp = tempfile.mkdtemp(prefix="buzzcheck-")
        subprocess.run(["git", "clone", "-q", "--depth", "1", a.target, tmp], check=True)
        root = Path(tmp)
        name = re.sub(r"(\.git)?/?$", "", a.target).split("github.com/")[-1]
    else:
        root = Path(a.target).resolve()
        name = root.name
    try:
        sha = subprocess.run(["git", "-C", str(root), "rev-parse", "--short=7", "HEAD"],
                             capture_output=True, text=True).stdout.strip()
    except Exception:
        pass
    import fnmatch
    files = [p for p in walk(root)
             if not any(fnmatch.fnmatch(str(p.relative_to(root)), g) for g in a.exclude)]
    hits, examples, nmd = scan_buzz(root, files)
    checks = scan_checks(root, files)
    panel, summary = render(name, sha, root, hits, examples, nmd, checks, a.width,
                            note=("excluding " + ", ".join(a.exclude)) if a.exclude else "")

    env = dict(os.environ)
    if env.get("TERM", "dumb") == "dumb":
        env["TERM"] = "xterm-256color"  # dumb TERM pins rich to 80 cols
    con = Console(record=True, width=a.width, force_terminal=True, color_system="truecolor", _environ=env)
    con.print(panel)
    if a.json:
        print(json.dumps(dict(target=a.target, sha=sha, **summary), indent=1))
    if a.svg or a.png:
        svg_path = a.svg or (a.png + ".svg")
        con.save_svg(svg_path, title=f"buzzcheck {name}", font_aspect_ratio=0.61)
        s = Path(svg_path).read_text()
        s = s.replace("Fira Code", "DejaVu Sans Mono")  # local font, no cdn
        s = re.sub(r"@font-face\s*\{[^}]*\}", "", s)
        Path(svg_path).write_text(s)
        if a.png:
            svg_to_png(svg_path, a.png)
            if not a.svg:
                os.unlink(svg_path)
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    main()
