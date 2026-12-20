"""Offline field form, traceability and operator log. Run like tests/mobile.py."""
from shutil import which
import sys

from playwright.sync_api import sync_playwright
from mobile import URL, local_only


def run(browser, engine, lang):
    page = browser.new_page(locale=lang, has_touch=True, is_mobile=engine != 'firefox',
                            viewport={'width': 320, 'height': 568}, service_workers='block',
                            reduced_motion='reduce')
    page.set_default_timeout(5000)
    errors = []
    page.route('**/*', local_only)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.add_init_script("localStorage.bv_authed='1'")
    page.goto(URL)
    js = page.evaluate
    js("""() => {
      window.__user={uid:'user1',email:'first@example.org'};
      S.seeds.a={code:'T01',crop:'Tomate',id:'a',unit:'semillas',init:250,brand:'Sativa',variety:'Marmande'};
      const n={id:'n',seedCode:'T01',crop:'Tomate',seeds:'80',used:80,germ:'87,5',sown:'2025-02-02',tray:5};
      S.nursery={n,b:{...n,id:'b',seedCode:'',variety:'Roma',tray:6},
        old:{...n,id:'old',seedCode:'',out:'2025-04-01'},later:{...n,id:'later',seedCode:'',sown:'2099-01-01'},
        other:{...n,id:'other',seedCode:'',crop:'Mangold'},gone:{...n,id:'gone',del:true}};
      S.lines['1-3'].plantings=[{id:'m',crop:'Mangold',share:'1/2',status:'Wächst'}];
      render();
    }""")
    page.tap('details.zone:first-of-type summary')
    page.tap('.card[data-k="1-3"]')
    page.tap('#sheet details summary')
    page.select_option('#fc', 'Tomate')
    assert js("Array.from($('#fieldSource').options,o=>o.value)") == ['', 'n', 'b', '@direct', '@purchase', '@other']
    for label in ['Marmande', 'Roma', 'T01']:
        assert label in page.text_content('#fieldSource')
    page.select_option('#fieldSource', 'n')
    assert page.input_value('#fs') == '1/2'
    assert page.input_value('#fieldTotal') == '70'
    assert js("sheet.scrollWidth<=sheet.clientWidth")
    page.fill('#fieldCount', '71')
    page.tap('[data-a=addpl]')
    assert js("L().plantings.length===1 && !L().audit")
    page.fill('#fieldCount', '25')
    page.fill('#fh', '2099-01-01')
    page.tap('[data-a=addpl]')
    page.wait_for_selector('#sheet .trace')
    assert 'Marmande' in page.locator('#sheet .trace').last.inner_text()
    assert js("""() => {
      const p=L().plantings[1];
      return p.nurseryId==='n' && p.count===25 && p.share==='1/2' && p.harvest==='2099-01-01'
        && p.by==='first@example.org' && L().audit[0].uid==='user1' && S.nursery.n.audit[0].uid==='user1'
        && sCalc(S.seeds.a).cur===170 && !S.seeds.a.audit;
    }""")
    assert page.is_disabled('[data-a=addpl]')
    js("window.__user={uid:'user2',email:'second@example.org'}")
    page.fill('#nt', 'Test')
    page.locator('#nt').blur()
    page.locator('[data-a=pst]').last.select_option('Erntebereit')
    assert js("L().audit.slice(-2).every(e=>e.uid==='user2') && L().plantings[1].by==='first@example.org'")
    page.reload()
    assert js("S.lines['1-3'].note==='Test' && nrows().find(r=>r.id==='n').remaining===45")
    page.tap('#bMenu')
    page.tap('[data-a=activity]')
    page.fill('#logSearch', 'user2')
    assert 'second@example.org' in page.inner_text('#logList')
    assert 'first@example.org' not in page.inner_text('#logList')
    assert ('Nota modificada' if lang == 'es' else 'Notiz geändert') in page.inner_text('#logList')
    assert js("sheet.scrollWidth<=sheet.clientWidth")
    js("closeSheet();sOpen('a')")
    assert '25' in page.inner_text('#sheet .hist')
    assert ('Línea 3' if lang == 'es' else 'Linie 3') in page.inner_text('#sheet .hist')
    js("closeSheet();cur='1-4';openSheet('');sheetRender()")
    page.select_option('#fc', 'Tomate')
    page.select_option('#fieldSource', 'n')
    assert js("$('#fieldTotal').readOnly && $('#fieldCount').max==='45'")
    page.fill('#fieldCount', '46')
    page.tap('[data-a=addpl]')
    assert js("L().plantings.length===0")
    page.fill('#fieldCount', '45')
    page.tap('[data-a=addpl]')
    page.wait_for_selector('#sheet .trace')
    assert js("nrows().find(r=>r.id==='n').remaining===0 && sCalc(S.seeds.a).cur===170")
    js("closeSheet();cur='1-5';openSheet('');sheetRender()")
    page.select_option('#fc', 'Tomate')
    assert js("!$('#fieldSource').querySelector('option[value=n]')")
    page.select_option('#fieldSource', '@other')
    page.fill('#fieldReason', 'Test')
    page.tap('[data-a=addpl]')
    assert js("L().plantings.length===1 && !L().plantings[0].nurseryId")
    # A change from another device must invalidate the line form.
    js("""() => {
      closeSheet();cur='1-6';openSheet('');sheetRender();
      S.lines[cur]={...L(),note:'Remote',u:Date.now()};
    }""")
    page.select_option('#fc', 'Tomate')
    page.select_option('#fieldSource', '@other')
    page.fill('#fieldReason', 'Test')
    page.tap('[data-a=addpl]')
    assert js("L().note==='Remote' && !L().plantings.length && !L().audit")
    # Create an article and sow a custom crop, then change its code as a second user.
    assert js("""() => {
      closeSheet();
      window.__user={uid:'operator',email:'one@example.org'};
      sForm(null,{crop:'Testgemüse',variety:'Spezial',code:'XYZ',init:50});
      $('#sf_code').value='XYZ';sSave();
      const seed=seedsAll().find(s=>s.code==='XYZ');
      nForm(null);$('#nf_seed').value=seed.code;nSeedPick(true);
      $('#nf_seeds').value='12';nSave(false);
      window.__user={uid:'editor',email:'two@example.org'};
      sForm(seed.id);$('#sf_code').value='XYZ2';sSave();
      sDel(seed.id);
      const row=nrows().find(r=>r.seedCode==='XYZ2');
      return row && !S.seeds[seed.id].del && sCalc(S.seeds[seed.id]).cur===38 &&
        [row,S.seeds[seed.id]].every(x=>x.by==='one@example.org' &&
          x.audit.map(e=>e.uid).join(',')==='operator,editor');
    }""")
    js("cur='1-7';openSheet('');sheetRender()")
    page.select_option('#fc', 'Testgemüse')
    assert 'Spezial' in page.text_content('#fieldSource')
    assert 'XYZ2' in page.text_content('#fieldSource')
    assert js("""() => {
      const row={note:'x'.repeat(19000)};
      for(let i=0;i<55;i++)record(row,'Test',i);
      return JSON.stringify(row).length<20000 && row.note.length===19000 &&
        row.audit.at(-1).info==='54' && row.audit.length<50;
    }""")
    assert not errors, errors
    page.close()
    print(engine, lang, 'OK', flush=True)


if __name__ == '__main__':
    engine = sys.argv[1] if len(sys.argv) > 1 else 'chromium'
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(executable_path=which('chromium') if engine == 'chromium' else None)
        for lang in ['de', 'es']:
            run(browser, engine, lang)
        browser.close()
