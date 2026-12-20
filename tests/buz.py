"""Run python -B tests/buz.py chromium /path/to/xlsx.full.min.js [fixture.json].
All external requests blocked. Optional fixture is written from the German run.
"""
import csv
import json
import sys
from io import BytesIO
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright
from mobile import URL, local_only


def run(browser, engine, lang):
    p = browser.new_page(locale=lang, viewport={'width':320, 'height':640}, has_touch=True,
                         is_mobile=engine != 'firefox', service_workers='block', reduced_motion='reduce')
    p.set_default_timeout(4500)
    errors = []
    p.on('pageerror',lambda error:errors.append(str(error)))
    p.on('dialog',lambda d:d.accept())
    p.route('**/*',local_only)
    p.add_init_script("localStorage.bv_authed='1'")
    p.goto(URL)
    js=p.evaluate
    js("""()=>{
      window.__user={uid:'demo',email:'demo@example.org'};
      sForm(null,{crop:'Tomate',variety:'Roma',brand:'Verde',lot:'LOT-7',init:100});
      $('#sf_code').value='T-01';sSave();
      window.seedId=seedsAll()[0].id;
      nForm(null);$('#nf_seed').value='T-01';nSeedPick(true);
      $('#nf_sown').value='2025-03-02';$('#nf_tray').value='5';
      $('#nf_seeds').value='50';nSave(false);
      window.batchId=nrows()[0].id;
      V='fields';render();
    }""")
    assert js("sCalc(S.seeds[seedId]).cur===50")
    def open_line(key):
        js("key=>{closeSheet();cur=key;openSheet('');sheetRender()}",key)
    def start(key,source,share):
        open_line(key)
        if not js("$('#sheet details').open"):
            p.tap('#sheet summary')
        p.select_option('#fc','Tomate')
        p.select_option('#fieldSource',source)
        p.select_option('#fs',share)
        p.fill('#fp','2025-04-01')
    def submit():
        assert js('sheet.scrollWidth<=sheet.clientWidth')
        p.tap('[data-a=addpl]')
        assert js("!$('#fieldSource')"),(errors,p.inner_text('#toast'))
        return js("L().plantings.at(-1).id")
    def harvest(pid,text):
        p.tap(f'[data-a=harvest][data-id="{pid}"]')
        p.fill('#db [name=d]','2025-06-03')
        p.fill('#db [name=y]',text)
        assert p.input_value('#db [name=y]')==text
        p.tap('#dok')
        p.wait_for_function('id=>L().history.some(x=>x.id===id)',arg=pid)
        return js('L().history.at(-1)')
    start('1-3',js('batchId'),'1/2')
    p.fill('#fieldTotal','45')
    p.fill('#fieldCount','25')
    nursery=submit()
    assert js("sCalc(S.seeds[seedId]).cur===50")
    start('1-3','@direct','1/4')
    for value in ('51','0','1.5'):
        p.fill('#fieldUsed',value)
        p.tap('[data-a=addpl]')
        assert js("L().plantings.length===1 && sCalc(S.seeds[seedId]).cur===50")
    p.fill('#fieldUsed','12')
    direct=submit()
    assert js("sCalc(S.seeds[seedId]).cur===38 && movesAll().length===1")
    start('1-3','@purchase','1/4')
    p.fill('#fieldCount','4')
    p.fill('#fieldVariety','Rio')
    p.fill('#fieldSupplier','Demo & Co.')
    purchase=submit()
    assert p.is_disabled('[data-a=addpl]')
    assert len({nursery,direct,purchase})==3
    assert js("L().plantings.map(p=>p.areaM2)") == [1.2,0.6,0.6]
    assert js("!Object.keys(S.moves).length")
    direct_row=harvest(direct,'2,75 kg')
    assert direct_row['yieldAmount']==2.75 and direct_row['yieldUnit']=='kg',direct_row
    assert direct_row['origin']['used']==12
    assert js("sCalc(S.seeds[seedId]).cur===38")
    bought=harvest(purchase,'2 Kisten + 1 kg')
    assert bought['yieldAmount'] is None and bought['yield']=='2 Kisten + 1 kg'
    assert bought['count']==4 and bought['origin']['supplier']=='Demo & Co.'
    nr=harvest(nursery,'8 Kisten')
    assert nr['origin']['batchUsed']==50 and nr['count']==25
    assert nr['nurseryId']==js('batchId') and nr['origin']['lot']=='LOT-7'
    start('2-1','@other','1/3')
    p.tap('[data-a=addpl]')
    assert js("!L().plantings.length")
    p.fill('#fieldReason','Versuch')
    other=submit()
    assert js("L().plantings[0].areaM2===0.86")
    assert harvest(other,'0 kg')['yieldAmount']==0
    # Exercise the real JSON download and the version-2 restore path.
    with p.expect_download() as saved:
        js("closeSheet();menu();$('#sheet [data-a=exp]').click()")
    snapshot=json.loads(saved.value.path().read_text())
    assert snapshot['lines']['1-3']['history'][0]==direct_row
    if lang=='de' and len(sys.argv)>3:
        Path(sys.argv[3]).write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+'\n')
    js("payload=>{closeSheet();S=fresh();applyData(payload)}",snapshot)
    p.reload()
    assert js("S.lines['1-3'].history.map(row=>row.id)")==[direct,purchase,nursery]
    assert js("sCalc(seedsAll()[0]).cur===38 && nrows()[0].remaining===20")
    js("""async()=>{
      const archive=await closeYear('2025');
      window.frozen=JSON.parse(await arcData(archive.id));
      const seed=seedsAll()[0];sForm(seed.id);
      $('#sf_code').value='T-02';$('#sf_var').value='Andere';$('#sf_brand').value='Neu';
      $('#sf_lot').value='LOT-8';sSave();
      S.nursery[nrows()[0].id].variety='Geändert';
      S.lines['1-2'].history.push({crop:'Alt',share:'1/1',plant:'2020-01-01',done:'2020-02-01',yield:'3 kg'});
    }""")
    assert js("frozen.lines['1-3'].history[0]")==direct_row
    assert js("seedsAll()[0].code==='T-02' && sCalc(seedsAll()[0]).cur===38")
    keys=js("['Pflanzungs-ID','Herkunftstyp','Marke','Sorte','Artikelnummer','Charge','Ertragsmenge','Ertragseinheit','Durchgänge','Saatgut-ID'].map(t)")
    ident,kind,brand,variety,code,lot,amount,unit,cycles,seed_key=keys
    with p.expect_download() as dl:
        js("doExport('','cyc','csv')")
    rows=list(csv.DictReader(dl.value.path().read_text(encoding='utf-8-sig').splitlines(),delimiter=';'))
    by_id={r[ident]:r for r in rows}
    assert set(by_id)=={'',direct,purchase,nursery,other}
    assert not by_id[''][kind] and not by_id[''][seed_key]
    for pid in (direct,nursery):
        assert [by_id[pid][k] for k in (brand,variety,code,lot)]==['Verde','Roma','T-01','LOT-7']
    assert by_id[direct][amount]=='2.75' and by_id[direct][unit]=='kg'
    if len(sys.argv)>2:
        from openpyxl import load_workbook
        p.add_script_tag(path=sys.argv[2])
        for action in ["doExport('','all','xlsx')","exportSeedXlsx()"]:
            with p.expect_download() as xlsx:
                js(action)
            book=load_workbook(BytesIO(xlsx.value.path().read_bytes()),data_only=True)
            header,*records=book[cycles].values
            result={r[header.index(ident)]:r for r in records}
            assert result[direct][header.index(amount)]==2.75
            assert result[nursery][header.index(brand)]=='Verde'
        assert book.worksheets[0]['K5'].value==38
        p.set_input_files('#file2',{'name':'reimport.xlsx','mimeType':'application/octet-stream',
                                     'buffer':xlsx.value.path().read_bytes()})
        p.wait_for_function("$('#toast').textContent.includes('Import')")
        assert js("sCalc(seedsAll()[0]).cur===38 && movesAll().length===1")
    # Same sowing, a second line after the article was renamed. The stock
    # follows the current code, the planting keeps the original sowing code.
    js("""async()=>{
      window.batchId=Object.keys(S.nursery)[0];window.seedId=seedsAll()[0].id;
      const r=nrows().find(r=>r.id===batchId);
      await saveTransplant(r,r.usable,'2025-04-02',[{key:'1-4',share:'1/1',count:20}]);
    }""")
    assert js("S.lines['1-4'].plantings[0].origin.seedCode==='T-01'")
    assert js("S.nursery[batchId].seedCode==='T-02' && sCalc(S.seeds[seedId]).cur===38")
    assert js("nrows().find(r=>r.id===batchId).remaining===0")
    assert not errors,errors
    print(engine,lang,'BUZ OK',flush=True)
    p.close()


if __name__=='__main__':
    engine=sys.argv[1] if len(sys.argv)>1 else 'chromium'
    with sync_playwright() as pw:
        browser=getattr(pw,engine).launch(executable_path=which('chromium') if engine=='chromium' else None)
        for lang in ('de','es'):
            run(browser,engine,lang)
        browser.close()
