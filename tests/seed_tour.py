"""Run python -B tests/seed_tour.py [chromium|webkit|firefox] from the repo root."""
from shutil import which
import sys

from playwright.sync_api import sync_playwright
from mobile import URL, local_only


def test_guide(browser, engine, language, size, with_stock):
    errors = []
    page = browser.new_page(locale=language, has_touch=True, is_mobile=engine != "firefox",
                            viewport=dict(zip(("width", "height"), size)), service_workers="block",
                            reduced_motion="reduce")
    page.set_default_timeout(5000)
    page.route("**/*", local_only)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script("localStorage.bv_authed='1';sessionStorage.bv_intro='1'")
    page.goto(URL)
    if with_stock:
        page.evaluate("S.seeds.a={id:'a',code:'MAN-001',crop:'Mangold',unit:'semillas',init:40}")
    page.tap('#nav [data-k=seeds]')
    page.tap('.seg [data-k=moves]')
    before = page.evaluate("JSON.stringify(S)")
    page.tap('#bTour')
    page.wait_for_function('TR_ && !TR_.busy')
    steps = page.evaluate("TR_.steps.map(step=>step[0])")
    picker = page.locator("#tour select")
    assert picker.locator("option").count() == len(steps)
    assert ("#mf_qty" in steps) == with_stock
    assert "Mangold" in page.inner_text("#tour") if language == "de" else "acelga" in page.inner_text("#tour")

    def wait_step(index):
        page.wait_for_function("i=>TR_ && !TR_.busy && TR_.i===i", arg=index)
        assert picker.input_value() == str(index)

    # Exercise direct entry into a sheet, reverse navigation, and return to the list.
    start = steps.index("#sf_init")
    picker.select_option(str(start))
    wait_step(start)
    assert page.input_value("#sf_init") == "1000"
    assert page.evaluate("sheet.inert")
    fields = page.evaluate("""Array.from(sheet.querySelectorAll('input,select'))
        .filter(e=>e.getClientRects().length).map(e=>'#'+e.id)""")
    assert set(fields) <= set(steps)
    page.tap('[data-tt=prev]')
    wait_step(start - 1)
    picker.select_option("0")

    for i, selector in enumerate(steps):
        wait_step(i)
        assert page.evaluate("""selector=>{
            const r=document.querySelector(selector).getBoundingClientRect();
            const spot=document.querySelector('#tour .ts').getBoundingClientRect();
            const c=document.querySelector('#tour .tc');
            const b=c.querySelector('[data-tt=next]').getBoundingClientRect();
            return Math.abs(spot.top+8-r.top)<2 && r.bottom>0 && r.top<innerHeight
                && c.scrollWidth<=c.clientWidth+1 && b.bottom<=innerHeight && b.top>=0
                && c.querySelector('.tx').clientHeight>0;
        }""", selector), (language, size, selector)
        page.tap('[data-tt=next]')
    page.wait_for_function('!TR_')
    assert page.evaluate("!sheet.inert && !tSheet() && SD.seg==='moves'")
    assert page.evaluate("JSON.stringify(S)") == before
    assert not errors, errors
    print(engine, language, size, len(steps), "steps OK", flush=True)
    page.close()


if __name__ == "__main__":
    engine = sys.argv[1] if len(sys.argv) > 1 else "chromium"
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(executable_path=which("chromium") if engine == "chromium" else None)
        test_guide(browser, engine, "de", (320, 568), False)
        test_guide(browser, engine, "es", (568, 320), True)
        browser.close()
