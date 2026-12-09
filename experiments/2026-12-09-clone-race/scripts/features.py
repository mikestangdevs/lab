"""Pre-registered feature checklist (12 checks) for the clone race. Selector-agnostic: every check finds elements
by their VISIBLE TEXT (or input placeholder), clicks at the element's on-screen center with the real mouse, and looks
for an observable change. Each check runs on a freshly loaded page. Written and committed before any counted run."""
import re

JS = r"""
() => {
  window.__vis = (el) => { const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return false;
    for (let e = el; e; e = e.parentElement) { const s = getComputedStyle(e);
      if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false; }
    return true; };
  window.__txt = (el) => (el.innerText || '').trim().replace(/\s+/g, ' ');
  // deepest visible elements whose whole visible text matches the regex
  window.__find = (src, flags) => { const R = new RegExp(src, flags || ''); const out = [];
    for (const el of document.querySelectorAll('body *')) {
      if (['SCRIPT','STYLE','NOSCRIPT','TEMPLATE'].includes(el.tagName)) continue;
      if (R.test(__txt(el)) && __vis(el)) out.push(el); }
    return out.filter(e => !out.some(o => o !== e && e.contains(o))); };
  window.__mark = (src, flags, pick) => { let m = __find(src, flags); if (!m.length) return null;
    m = m.map(e => [e, e.getBoundingClientRect()]);
    if (pick === 'rightmost') m.sort((a, b) => b[1].x - a[1].x);
    const el = m[0][0]; document.querySelectorAll('[data-labk]').forEach(e => e.removeAttribute('data-labk'));
    el.setAttribute('data-labk', '1');
    let a = el.closest('button,a,[role=button],[role=tab],summary,label,[onclick]') || el.parentElement || el;
    a.setAttribute('data-laba', '1'); return true; };
}
"""

def setup(pg):
    pg.evaluate(JS)

def visible(pg, src, flags=""):
    setup(pg)
    return pg.evaluate("([s,f]) => __find(s,f).length", [src, flags]) > 0

def body_text(pg):
    return pg.evaluate("() => document.body ? document.body.innerText : ''")

def anchor_html(pg):
    return pg.evaluate("() => { const a = document.querySelector('[data-laba]'); return a ? a.outerHTML.replace(/ data-lab[ak]=\"1\"/g,'') : null }")

def click_marked(pg):
    loc = pg.locator("[data-labk]").first
    loc.scroll_into_view_if_needed(timeout=3000)
    b = loc.bounding_box()
    pg.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    pg.wait_for_timeout(700)

def click_changes(pg, src, flags="", pick=None, need=None):
    """click the element whose visible text matches src; pass if page text changed (or the clicked control's own
    markup changed: class/aria/text toggle). `need`: regex that must newly appear in the page text."""
    setup(pg)
    if not pg.evaluate("([s,f,p]) => __mark(s,f,p)", [src, flags, pick]): return False, "element not found"
    t0, h0, u0 = body_text(pg), anchor_html(pg), pg.url
    try: click_marked(pg)
    except Exception as e: return False, f"click failed: {str(e)[:120]}"
    try: setup(pg); t1, h1 = body_text(pg), anchor_html(pg)
    except Exception: return False, "page broke after click"
    if need is not None:
        n0, n1 = len(re.findall(need, t0, re.I)), len(re.findall(need, t1, re.I))
        return n1 > n0, f"required text count {n0}->{n1}"
    if t1 != t0: return True, "page text changed"
    if h0 is not None and h1 is not None and h1 != h0: return True, "control state changed"
    return False, "nothing changed" + (" (url changed only)" if pg.url != u0 else "")

def type_into(pg, placeholder_src, text_src, typed):
    """focus an input by placeholder/aria-label (or by clicking the element showing text_src) and type"""
    setup(pg)
    sel = pg.evaluate("""(s) => { const R = new RegExp(s, 'i');
      for (const el of document.querySelectorAll('input,textarea,[contenteditable=true],[contenteditable=""]')) {
        const p = (el.getAttribute('placeholder') || '') + ' ' + (el.getAttribute('aria-label') || '');
        if (R.test(p) && __vis(el)) { el.setAttribute('data-labk','1'); return true } } return false }""", placeholder_src)
    if not sel and not pg.evaluate("([s,f]) => __mark(s,f)", [text_src, "i"]): return False, "no input found"
    try: click_marked(pg)
    except Exception as e: return False, f"click failed: {str(e)[:120]}"
    pg.keyboard.type(typed, delay=30); pg.wait_for_timeout(1200)
    return True, "typed"

FILES = ["Documentation", "LICENSES", "arch", "block", "certs", "crypto", "drivers", "fs", "include", "init",
         "io_uring", "ipc", "kernel"]

def f01_header_nav(pg):
    miss = [w for w in ["Products", "Developers", "Businesses", "Resources", "Pricing"] if not visible(pg, rf"^{w}\W*$")]
    return not miss, f"missing {miss}" if miss else "all 5"

def f02_header_search(pg):
    ok, why = type_into(pg, r"search", r"^Search\b", "kernel")
    if not ok: return ok, why
    v = pg.evaluate("() => { const a = document.activeElement; return a ? (a.value || a.innerText || '') : '' }")
    return "kernel" in v, f"active element value={v[:40]!r}"

def f03_repo_tabs(pg):
    miss = [w for w in ["Code", "Actions", "Projects", "Security( and quality)?", "Insights"] if not visible(pg, rf"^\W*{w}\W*$")]
    return not miss, f"missing {miss}" if miss else "all 5"

def f04_tab_switch(pg):
    return click_changes(pg, r"^\W*Actions\W*$")

def f05_star(pg):
    return click_changes(pg, r"^Star(\b|\d)")

def f06_notifications(pg):
    return click_changes(pg, r"^Notifications\W*$")

def f07_branch_menu(pg):
    return click_changes(pg, r"^master\W*$")

def f08_code_menu(pg):
    return click_changes(pg, r"^\W*Code\W*$", pick="rightmost", need=r"clone|https://|\.git\b|ssh|download zip")

def n_visible(pg, src, flags=""):
    setup(pg)
    return pg.evaluate("([s,f]) => __find(s,f).length", [src, flags])

def f09_go_to_file_filter(pg):
    """pass if typing 'dri' filters the file list (drivers stays, Documentation hides) OR opens results:
    more visible elements whose text contains 'dri' than before typing"""
    n0 = n_visible(pg, r"dri", "i")
    ok, why = type_into(pg, r"go to file", r"^Go to file\b", "dri")
    if not ok: return ok, why
    d, doc, n1 = visible(pg, r"^drivers$"), visible(pg, r"^Documentation$"), n_visible(pg, r"dri", "i")
    return (d and not doc) or n1 > n0, f"drivers visible={d}, Documentation visible={doc}, 'dri' matches {n0}->{n1}"

def f10_file_list(pg):
    found = [f for f in FILES if visible(pg, rf"^{re.escape(f)}$")]
    return len(found) >= 12, f"{len(found)}/13 file names visible"

def f11_about_sidebar(pg):
    miss = [w for w in ["About", "Linux kernel source tree", "Releases", r"Contributors( \S+)?"] if not visible(pg, rf"^{w}$")]
    return not miss, f"missing {miss}" if miss else "all 4"

def f12_folder_click(pg):
    return click_changes(pg, r"^drivers$")

CHECKS = [f01_header_nav, f02_header_search, f03_repo_tabs, f04_tab_switch, f05_star, f06_notifications,
          f07_branch_menu, f08_code_menu, f09_go_to_file_filter, f10_file_list, f11_about_sidebar, f12_folder_click]
