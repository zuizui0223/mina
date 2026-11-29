"""Inspect the public provider UI; do not submit identity, login or permission forms."""
import json,sys,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    ctx=browser.new_context(accept_downloads=True)
    page=ctx.new_page()
    res=[]
    page.on("response",lambda r:res.append(dict(url=r.url,status=r.status,content_type=r.headers.get('content-type',''))) if r.request.resource_type in ('xhr','fetch','document') else None)
    page.goto('https://data.aad.gov.au/eds/6226/download',wait_until='domcontentloaded',timeout=60000)
    page.wait_for_timeout(7000)
    body=page.locator('body').inner_text()
    (out/'page.txt').write_text(body)
    (out/'page.html').write_text(page.content())
    (out/'controls.json').write_text(json.dumps(page.locator('a, button, input, select, textarea').evaluate_all("(els)=>els.map(e=>({tag:e.tagName,text:e.innerText,href:e.getAttribute('href'),type:e.getAttribute('type'),name:e.getAttribute('name'),label:e.getAttribute('aria-label')}))"),indent=2))
    print('PAGE',body[:8000],flush=True)
    (out/'requests.json').write_text(json.dumps(res,indent=2))
    browser.close()
