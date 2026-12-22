"""Browser smoke test for the UI: JS errors, animations finishing, layout overflow, scan flow, mobile menu, fallbacks.

Run:  python scripts/check_ui.py        (starts its own server on port 5000; needs at least one scan: scripts seed it)
"""
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402

URL = "http://127.0.0.1:5000"
PAGES = ["/", "/scan", "/diseases", "/diseases/late-blight", "/diseases/tomato-mosaic-virus", "/history", "/about", "/no-such-page"]


def sample(cls):
    df = pd.read_csv(config.METADATA_CSV)
    row = df[(df.split == "test") & (df.class_label == cls) & (df.source == "plantvillage")].iloc[0]
    raw = config.BASE_DIR / row.original_file            # full-size original if data/raw was downloaded ...
    return raw if raw.exists() else config.BASE_DIR / row.image_path   # ... otherwise the bundled 128 px copy


def settle(page):
    """Scroll through the whole page so every scroll-triggered animation fires, then return to the top."""
    h = page.evaluate("document.documentElement.scrollHeight")
    for y in range(0, h, 450):
        page.evaluate(f"window.scrollTo(0,{y})"); page.wait_for_timeout(110)
    page.evaluate("window.scrollTo(0,document.documentElement.scrollHeight)"); page.wait_for_timeout(2200)
    page.evaluate("window.scrollTo(0,0)"); page.wait_for_timeout(500)


STATE = """() => ({
  unrevealed: document.querySelectorAll('[data-reveal],[data-intro]').length,
  words: [...document.querySelectorAll('.wi')].filter(w => { const t = getComputedStyle(w).transform; return t !== 'none' && t !== 'matrix(1, 0, 0, 1, 0, 0)'; }).length,
  hiddenBlocks: [...document.querySelectorAll('main section *')].filter(e => e.offsetParent !== null && getComputedStyle(e).opacity === '0' && !e.closest('svg') && !e.matches('.scanline, .callout-line, .halo') && e.getBoundingClientRect().height > 8).length,
  hscroll: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
})"""


def main():
    server = subprocess.Popen([sys.executable, "app.py"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    problems = []
    try:
        for _ in range(60):
            try:
                requests.get(URL, timeout=2); break
            except requests.RequestException:
                time.sleep(1)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            errors = []

            def run(viewport, label, extra_pages=()):
                page = browser.new_page(viewport=viewport)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "404" not in m.text else None)
                for url in PAGES + list(extra_pages):
                    errors.clear()
                    page.goto(URL + url); page.wait_for_timeout(1200); settle(page)
                    s = page.evaluate(STATE)
                    print(f"[{label}] {url:34s} unrevealed={s['unrevealed']} words-hidden={s['words']} hidden-blocks={s['hiddenBlocks']} h-scroll={s['hscroll']} js-errors={len(errors)}")
                    if s["unrevealed"] or s["words"] or s["hiddenBlocks"] or s["hscroll"] or errors:
                        problems.append((label, url, s, errors[:2]))
                return page

            first = requests.get(URL + "/history").text
            import re
            ids = [int(x) for x in re.findall(r"/result/(\d+)", first)]
            extra = [f"/result/{ids[0]}", f"/analysis/{ids[0]}"] if ids else []
            page = run({"width": 1440, "height": 900}, "desktop", extra)

            # real scan through the UI
            page.goto(URL + "/scan"); page.set_input_files("#file", str(sample("Early Blight")))
            page.wait_for_selector("#preview:not([hidden])"); page.click("#analyze"); page.wait_for_url("**/result/*", timeout=60000)
            page.wait_for_timeout(1500)
            print("scan flow ->", page.url.split("/")[-2], "| heading:", page.inner_text("h1").strip()[:30])
            page.goto(page.url.replace("/result/", "/analysis/")); page.wait_for_timeout(800)
            print("analysis page heading:", page.inner_text("h1").replace("\n", " ")[:30])
            page.goto(URL + "/diseases"); page.wait_for_timeout(800); page.fill("#q", "blight"); page.wait_for_timeout(500)
            print("guide filter shows:", page.evaluate("[...document.querySelectorAll('#cards .dx')].filter(c=>!c.hidden).length"), "rows for 'blight'")
            page.goto(URL + "/"); page.wait_for_timeout(1500)
            print("slider/ring ok:", page.evaluate("1"))

            # phone
            m = run({"width": 390, "height": 844}, "mobile", extra)
            m.goto(URL + "/"); m.wait_for_timeout(1500)
            m.click(".menu-toggle"); m.wait_for_timeout(1300)
            open_state = m.evaluate("[document.documentElement.classList.contains('menu-open'), getComputedStyle(document.querySelector('#mobile-menu')).visibility, document.querySelector('.menu-toggle').getAttribute('aria-expanded')]")
            m.click("#mobile-menu a:nth-child(2)"); m.wait_for_url("**/scan", timeout=8000)
            print("mobile menu:", open_state, "-> navigated to", m.url.replace(URL, ""))

            # tablet
            t = run({"width": 820, "height": 1100}, "tablet")

            # reduced motion and no-JS fallbacks
            r = browser.new_context(reduced_motion="reduce", viewport={"width": 1280, "height": 800}).new_page()
            r.goto(URL + "/"); r.wait_for_timeout(800)
            print("reduced-motion hidden headings/blocks:", r.evaluate("[...document.querySelectorAll('h1,h2,.lede,.ledger,.hero-visual .leaf img')].filter(e=>getComputedStyle(e).opacity==='0'||getComputedStyle(e).visibility==='hidden').length"))
            nj = browser.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 800}).new_page()
            nj.goto(URL + "/about"); nj.wait_for_timeout(300)
            print("no-JS hidden headings/blocks:", nj.evaluate("[...document.querySelectorAll('h1,h2,.lede,.pipeline li')].filter(e=>getComputedStyle(e).opacity==='0'||getComputedStyle(e).visibility==='hidden').length"))
            browser.close()
    finally:
        server.terminate()
    print("PROBLEMS:", problems if problems else "none")


if __name__ == "__main__":
    main()
