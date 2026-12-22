"""Start the real server, scan real test images through the UI, and save genuine screenshots.

Run:  python scripts/take_screenshots.py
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

OUT = config.BASE_DIR / "reports" / "screenshots"
URL = "http://127.0.0.1:5000"


def pick(cls, source="plantvillage", n=1, skip=0):
    df = pd.read_csv(config.METADATA_CSV)
    rows = df[(df.split == "test") & (df.class_label == cls) & (df.source == source)].iloc[skip:skip + n]
    return [config.BASE_DIR / p for p in rows.original_file]   # full-resolution originals (read only)


def settle(page):
    """Scroll through the page so every scroll reveal / stroke animation has played, then return to top."""
    h = page.evaluate("document.documentElement.scrollHeight")
    for y in range(0, h, 500):
        page.evaluate(f"window.scrollTo(0,{y})"); page.wait_for_timeout(100)
    page.evaluate("window.scrollTo(0,document.documentElement.scrollHeight)"); page.wait_for_timeout(1900)
    page.evaluate("window.scrollTo(0,0)"); page.wait_for_timeout(500)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen([sys.executable, "app.py"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                requests.get(URL, timeout=2); break
            except requests.RequestException:
                time.sleep(1)
        # seed history with real images through the real API
        seed = []
        for cls, src, n in [("Healthy", "plantvillage", 2), ("Early Blight", "plantvillage", 2), ("Late Blight", "plantvillage", 2),
                            ("Septoria Leaf Spot", "plantvillage", 1), ("Tomato Yellow Leaf Curl Virus", "plantvillage", 1),
                            ("Bacterial Spot", "plantvillage", 1), ("Leaf Mold", "plantdoc", 1), ("Late Blight", "plantdoc", 1)]:
            seed += pick(cls, src, n)
        for p in seed:
            with open(p, "rb") as fh:
                r = requests.post(f"{URL}/api/scan", files={"image": (p.name, fh, "image/jpeg")}); r.raise_for_status()
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            def shot(name, full=True):
                page.wait_for_timeout(700); settle(page); page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
            page.goto(URL + "/scan"); shot("02_scanner_empty")
            # real UI flow: choose a file, preview, analyze
            target = pick("Late Blight", "plantvillage", 1, skip=5)[0]
            page.set_input_files("#file", str(target))
            page.wait_for_selector("#preview:not([hidden])"); shot("03_scanner_preview")
            page.click("#analyze"); page.wait_for_url("**/result/*", timeout=60000)
            page.wait_for_load_state("networkidle"); shot("04_result")
            result_url = page.url
            page.goto(result_url.replace("/result/", "/analysis/")); shot("05_analysis")
            page.goto(URL + "/"); page.wait_for_timeout(2500); page.screenshot(path=str(OUT / "01a_home_hero.png")); shot("01_dashboard")
            page.goto(URL + "/diseases"); shot("06_disease_guide")
            page.goto(URL + "/diseases/late-blight"); shot("07_disease_detail")
            page.goto(URL + "/history"); shot("08_history")
            page.goto(URL + "/about"); shot("09_about")
            mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            mobile.goto(result_url); mobile.wait_for_timeout(3200); mobile.screenshot(path=str(OUT / "10_mobile_result.png"), full_page=False)
            mobile.goto(URL + "/"); mobile.wait_for_timeout(3200); mobile.screenshot(path=str(OUT / "11_mobile_home.png"), full_page=False)
            mobile.click(".menu-toggle"); mobile.wait_for_timeout(1600); mobile.screenshot(path=str(OUT / "12_mobile_menu.png"), full_page=False)
            browser.close()
        print("screenshots saved:", sorted(p.name for p in OUT.glob("*.png")))
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
