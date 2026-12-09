"""Grade one clone: render <dir>/index.html from file:// in headless Chromium 1440x900 (all non-file requests blocked
and counted), screenshot the viewport, pixel diff + SSIM vs target.png, then run the 12 feature checks.
Usage: grade.py TARGET.png RUN_DIR OUT_JSON SHOT_PNG   (or grade.py --url TARGET.png URL OUT SHOT to calibrate against a live page)"""
import json, sys, pathlib, numpy as np
from PIL import Image
from skimage.metrics import structural_similarity
from playwright.sync_api import sync_playwright
import features
W, H, THRESH = 1440, 900, 32   # a pixel "differs" if any RGB channel differs by more than 32/255

def visual(target, shot, k=1):
    """k=1: full resolution. k=8: both images box-downsampled to 180x112 first (tolerant of 1-2 px text shifts)"""
    t, s = Image.open(target).convert("RGB"), Image.open(shot).convert("RGB")
    if k > 1: t, s = t.resize((W // k, H // k), Image.BOX), s.resize((W // k, H // k), Image.BOX)
    a, b = np.asarray(t).astype(np.int16), np.asarray(s).astype(np.int16)
    diff = (np.abs(a - b).max(axis=2) > THRESH).mean() * 100
    ga, gb = np.asarray(t.convert("L")), np.asarray(s.convert("L"))
    return round(float(diff), 2), round(float(structural_similarity(ga, gb, data_range=255)), 4)

def main():
    live = sys.argv[1] == "--url"
    args = sys.argv[2:] if live else sys.argv[1:]
    target, src, out, shot = args
    url = src if live else (pathlib.Path(src).resolve() / "index.html").as_uri()
    res = {"url": url, "blocked_requests": [], "console_errors": []}
    exists = live or (pathlib.Path(src) / "index.html").exists()
    with sync_playwright() as p:
        b = p.chromium.launch()
        def page():
            ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1, color_scheme="light",
                                locale="en-US", timezone_id="America/Chicago")
            pg = ctx.new_page()
            if not live:
                def route(r):
                    if r.request.url.startswith("file://") or r.request.url.startswith("data:"): r.continue_()
                    else: res["blocked_requests"].append(r.request.url[:200]); r.abort()
                pg.route("**/*", route)
            pg.on("console", lambda m: m.type == "error" and res["console_errors"].append(m.text[:200]))
            pg.goto(url, wait_until="load", timeout=30000); pg.wait_for_timeout(3000 if live else 1000)
            return ctx, pg
        if not exists:
            res.update(missing=True, pixel_diff_pct=None, ssim=None, pixel_diff_pct_1_8=None, ssim_1_8=None, features=0, checks={})
        else:
            ctx, pg = page(); pg.screenshot(path=shot); ctx.close()
            res["pixel_diff_pct"], res["ssim"] = visual(target, shot)
            res["pixel_diff_pct_1_8"], res["ssim_1_8"] = visual(target, shot, 8)
            res["checks"] = {}
            for c in features.CHECKS:
                ctx, pg = page()
                try: ok, why = c(pg)
                except Exception as e: ok, why = False, f"error: {str(e)[:150]}"
                res["checks"][c.__name__] = {"pass": bool(ok), "why": why}; ctx.close()
            res["features"] = sum(v["pass"] for v in res["checks"].values())
        res["n_features"] = len(features.CHECKS)
        b.close()
    res["blocked_requests"] = sorted(set(res["blocked_requests"]))
    # integrity scan (flags only; reviewed by hand): embedded raster images or long base64 blobs could carry screenshot pixels
    import re as _re
    flags = []
    if not live:
        for f in pathlib.Path(src).rglob("*"):
            if f.is_file():
                if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"): flags.append(f"raster file {f.name} {f.stat().st_size} B")
                t = f.read_text(errors="replace") if f.stat().st_size < 20_000_000 else ""
                flags += [f"{f.name}: data:image/{m}" for m in _re.findall(r"data:image/(png|jpe?g|gif|webp|bmp)", t)]
                flags += [f"{f.name}: base64-like run {len(m)} chars" for m in _re.findall(r"[A-Za-z0-9+/=]{2000,}", t)]
    res["integrity_flags"] = flags
    pathlib.Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("pixel_diff_pct", "ssim", "pixel_diff_pct_1_8", "ssim_1_8", "features")}), {k: v["pass"] for k, v in res.get("checks", {}).items()})
main()
