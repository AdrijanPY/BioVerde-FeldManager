"""Offline browser regression checks. Run python tests/mobile.py [chromium|webkit|firefox]."""
from pathlib import Path
from shutil import which
import sys

from playwright.sync_api import sync_playwright

HTML = Path(__file__).resolve().parents[1].joinpath("index.html").read_text()
URL = "https://test.invalid/"
SIZES = [(320, 568), (360, 740), (375, 667), (390, 844), (430, 932),
         (568, 320), (844, 390), (768, 1024), (1024, 768), (1440, 900)]


def local_only(route):
    if route.request.url == URL:
        route.fulfill(body=HTML, content_type="text/html")
    else:
        route.abort()


def check_scroll(page):
    # Keep animations on. Changing the sticky header height used to cause a
    # scroll anchoring loop, even after the finger stopped moving.
    page.locator("details.zone summary").first.tap()
    page.wait_for_timeout(450)
    height = page.evaluate("document.body.scrollHeight")
    page.evaluate("window.positions=[];addEventListener('scroll',()=>positions.push(scrollY));scrollTo(0,115)")
    page.wait_for_timeout(650)
    assert page.evaluate("positions.length && positions.every(y=>Math.abs(y-115)<=1)"), page.evaluate("positions")
    assert page.evaluate("document.body.scrollHeight") == height
    assert page.evaluate("""() => {
        const bottom=document.querySelector('.mast').getBoundingClientRect().bottom;
        return document.querySelector('.field-tools').getBoundingClientRect().bottom<=bottom+1
            && document.elementFromPoint(100,bottom+40).closest('main')!==null;
    }""")
    page.evaluate("scrollTo(0,80)")
    page.wait_for_timeout(350)
    page.locator("#q").tap()
    page.fill("#q", "L5")
    assert page.locator(".card[data-k='1-5']").is_visible()
    page.evaluate("scrollTo(0,160)")
    page.wait_for_timeout(300)
    assert page.evaluate("""document.activeElement.id==='q' &&
        document.querySelector('#q').getBoundingClientRect().top>=0""")
    page.fill("#q", "")
    page.locator("#q").blur()


def check_layout(page, size, language):
    w, h = size
    page.set_viewport_size({"width": w, "height": h})
    for view in ("fields", "nursery", "seeds", "book", "stats"):
        page.locator(f'#nav [data-k="{view}"]').tap()
        assert page.get_attribute("body", "data-v") == view
        overflow = page.evaluate("""() => {
          const items = document.querySelectorAll('html, h1, #nav, #nav button, #list, #sheet.on, dialog[open]');
          return Array.from(items).filter(e=>e.scrollWidth>e.clientWidth+1)
            .map(e=>[e.id||e.tagName,e.scrollWidth-e.clientWidth]);
        }""")
        assert not overflow, (language, size, view, overflow)
    page.evaluate("$('#login').hidden=false;$('#login').scrollTop=$('#login').scrollHeight")
    assert page.locator("#lform button").evaluate("e=>e.getBoundingClientRect().bottom<=innerHeight+1")
    page.evaluate("$('#login').hidden=true")


def run(browser, engine, language):
    errors = []
    page = browser.new_page(locale=language, has_touch=True, is_mobile=engine != "firefox",
                            viewport={"width": 375, "height": 667}, service_workers="block")
    page.set_default_timeout(5000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", local_only)
    page.add_init_script("localStorage.bv_authed='1';sessionStorage.bv_intro='1'")
    page.goto(URL)
    check_scroll(page)
    page.emulate_media(reduced_motion="reduce")
    page.evaluate("""() => {
      S.lines['1-1'].plantings.push({id:'p',crop:'Mangold',share:'1/2',plant:today(),status:'Wächst'});
      S.nursery.n={id:'n',crop:'Mangold',tray:5,seeds:50,sown:today()};
      S.seeds.s={id:'s',crop:'Mangold',code:'M-1',unit:'semillas',init:100};
      NF.gridOpen=true;
    }""")
    for size in SIZES:
        check_layout(page, size, language)
    page.set_viewport_size({"width": 320, "height": 568})
    page.locator('#nav [data-k=fields]').tap()
    page.evaluate("openZ.add('1');render()")
    page.locator('.card[data-k="1-1"]').tap()
    page.locator('[data-a=edpl]').tap()
    assert page.evaluate("$('#dlg').scrollWidth <= $('#dlg').clientWidth")
    page.locator("#dno").tap()
    page.locator('#sheet [data-a=close]').tap()
    page.locator('#nav [data-k=nursery]').tap()
    page.locator('#fab').tap()
    page.evaluate("sheet.scrollTop=sheet.scrollHeight")
    page.locator('#scrim').tap(position={"x": 8, "y": 8})
    page.locator('#fab').tap()
    assert page.evaluate("sheet.scrollTop===0 && sheet.scrollWidth<=sheet.clientWidth")
    assert not errors, errors
    print(engine, language, "OK", flush=True)
    page.close()


if __name__ == "__main__":
    engine = sys.argv[1] if len(sys.argv) > 1 else "chromium"
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(executable_path=which("chromium") if engine == "chromium" else None)
        for language in ("de", "es"):
            run(browser, engine, language)
        browser.close()
