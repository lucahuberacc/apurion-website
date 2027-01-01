"""Steuerfüsse aller Aargauer Gemeinden 2010–2026: offizieller Export der ESTV (Steuerrechner, Grunddaten, Knopf «Export tax multipliers»).
Ein Aufruf je Jahr, Ausgabe als JSON im Protokoll, schreibt nichts ins Repo. Aufruf: Workflow «probe»."""
import json, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright", "openpyxl"], check=True)
subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True, stdout=subprocess.DEVNULL)
import openpyxl
from playwright.sync_api import sync_playwright

URL = "https://swisstaxcalculator.estv.admin.ch/#/taxdata/tax-rates"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for y in range(2010, 2027):
        for a in range(2):
            p = b.new_context(accept_downloads=True, locale="en-GB", viewport={"width": 1280, "height": 1000}).new_page()
            p.set_default_timeout(45000)
            try:
                p.goto(URL)
                p.get_by_role("radio", name="By canton").wait_for(state="attached")
                p.get_by_text("By canton", exact=True).first.click()
                p.get_by_text("Aargau", exact=True).first.click()
                p.get_by_text(str(y), exact=True).first.click()
                p.get_by_role("button", name="Show tax multipliers").click()
                with p.expect_download() as d:
                    p.get_by_role("button", name="Export tax multipliers").click()
                f = f"/tmp/ag_{y}.xlsx"
                d.value.save_as(f)
                rows = [[c for c in r] for r in openpyxl.load_workbook(f, data_only=True).active.iter_rows(values_only=True)]
                if y in (2010, 2026):
                    print("KOPF", json.dumps(rows[:7], ensure_ascii=False, default=str))
                out = {}
                for r in rows:
                    ids = [i for i, c in enumerate(r) if str(c).replace(".0", "").isdigit() and 4001 <= float(c) <= 4399]
                    if ids:
                        i = ids[0]
                        name = next((c for c in r if isinstance(c, str) and len(c) > 2), "")
                        out[str(int(float(r[i])))] = [name] + [c for c in r[i + 1:] if c is not None and not (isinstance(c, str) and not c.replace(".", "").isdigit())][:2]
                print("DATEN", json.dumps({"y": y, "n": len(out), "m": out}, ensure_ascii=False), flush=True)
                break
            except Exception as e:
                print("FEHLER", y, type(e).__name__, str(e)[:300], "|", p.url, "|", (p.inner_text("body") or "")[:200].replace("\n", " "), flush=True)
            finally:
                p.context.close()
            time.sleep(5)
        time.sleep(2)
    b.close()
