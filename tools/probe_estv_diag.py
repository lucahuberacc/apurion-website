"""Einmalige Diagnose: Welche Anfrage des ESTV-Steuerrechners scheitert im Workflow? Gibt nur Status und Anfang der Antwort aus."""
import subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True, stdout=subprocess.DEVNULL)
from playwright.sync_api import sync_playwright


def show(r):
    if r.request.resource_type in ("xhr", "fetch", "document"):
        try:
            t = r.text()[:220].replace("\n", " ")
        except Exception as e:
            t = type(e).__name__
        print("NETZ", r.status, r.request.method, r.url[:150], "|", (r.request.post_data or "")[:200], "|", t, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(viewport={"width": 1280, "height": 1000})
    p.on("response", show)
    p.on("requestfailed", lambda r: print("AUSFALL", r.url[:150], r.failure, flush=True))
    p.on("pageerror", lambda e: print("SEITE", str(e)[:300], flush=True))
    p.goto("https://swisstaxcalculator.estv.admin.ch/#/taxdata/tax-rates")
    p.wait_for_timeout(15000)
    print("TEXT", p.inner_text("body")[:500].replace("\n", " "))
    b.close()
