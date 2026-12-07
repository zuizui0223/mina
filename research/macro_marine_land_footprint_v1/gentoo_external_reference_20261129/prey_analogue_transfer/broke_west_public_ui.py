"""Read public download UI only. Never submit identity or request forms."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(headless=True)
    c=b.new_context()
    page=c.new_page()
    page.goto("https://data.aad.gov.au/eds/1547/download",wait_until="domcontentloaded",timeout=60000)
    page.wait_for_timeout(7000)
    body=page.locator("body").inner_text()
    controls=page.locator("a, button, input, select, textarea").evaluate_all("(els)=>els.map(e=>({tag:e.tagName,text:e.innerText,href:e.getAttribute('href'),type:e.getAttribute('type'),name:e.getAttribute('name'),label:e.getAttribute('aria-label'),required:e.required||false}))")
    rec={"url":page.url,"body":body[:8000],"controls":controls,"identity_submitted":False,"request_submitted":False,"effect_estimates_computed":False}
    (out/"ui_receipt.json").write_text(json.dumps(rec,indent=2))
    print("BROKE_PUBLIC_UI "+json.dumps(rec,ensure_ascii=False),flush=True)
    b.close()
