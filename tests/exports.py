"""python -B tests/exports.py [local path to xlsx.full.min.js 0.18.5]

Playwright and openpyxl. Without SheetJS, check the proposal and CSV files only.
"""
import csv
import sys
from io import BytesIO
from shutil import which

from playwright.sync_api import sync_playwright
from mobile import URL, local_only


def check(page, lang):
    js = page.evaluate
    js("""() => {
      S.seeds.a={id:'a',code:'TOM-001',crop:'Tomate',unit:'semillas',init:100,germ:'90'};
      S.nursery.n={id:'n',seedCode:'TOM-001',crop:'Tomate',tray:5,sown:'2023-12-31',
                   seeds:'80',used:80,germ:'87,5'};
      S.lines['1-1'].history.push({crop:'Salat',plant:'2022-01-01',done:'2022-02-01'});
      transplant('n');
    }""")
    assert page.input_value('[name=usable]') == '70'
    assert js("""['87.5','87,5 %','0','','100'].map(germ=>
        suggestedPlants({...S.nursery.n,germ},80))""") == [70, 70, 0, 72, 80]
    assert js("suggestedPlants({},80)") == 80
    js("""async () => {
      await saveTransplant(S.nursery.n,70,'2024-01-10',[{key:'1-3',share:'1/2',count:30}]);
      S.nursery.n.germ='100';
      transplant('n');
    }""")
    assert page.input_value('[name=usable]') == '70'
    js("""async () => {
      await saveTransplant(nrows()[0],70,'2025-01-10',[{key:'1-4',share:'1/1',count:40}]);
      const line=S.lines['1-3'];
      line.history.push({...line.plantings.pop(),done:'2024-03-10',treatments:[]});
      closeSheet();expSheet();
    }""")
    assert js("dataSets('2024').plants.length===1 && dataSets('2024').nur.length===1")
    assert js("dataSets('2025').plants.length===1 && sCalc(S.seeds.a).cur===20")
    assert page.locator('#ex_k option[value=plants]').inner_text() == (
        'Auspflanzungen' if lang == 'de' else 'Trasplantes')

    def download(expression):
        with page.expect_download(timeout=5000) as result:
            js(expression)
        return result.value.path().read_bytes()

    ident, count, line, done, link_sheet = js(
        "['Anzucht-ID','Ausgepflanzte Jungpflanzen','Linie','Erntedatum','Auspflanzungen'].map(t)")
    for kind in ['cyc', 'nur', 'plants']:
        data = download(f"doExport('', '{kind}', 'csv')")
        rows = list(csv.DictReader(data.decode('utf-8-sig').splitlines(), delimiter=';'))
        if kind == 'nur':
            assert len(rows) == 1 and rows[0][count] == '70' and rows[0][ident] == 'n'
            assert '1-3 (30' in str(rows) and '1-4 (40' in str(rows)
        else:
            if kind == 'cyc':
                assert len(rows) == 3 and rows[0][ident] == rows[0][count] == ''
            linked = [r for r in rows if r[ident] == 'n']
            assert [(r[line], r[count]) for r in linked] == [('3', '30'), ('4', '40')]
            assert linked[0][done] and not linked[1][done]
    if len(sys.argv) > 1:
        from openpyxl import load_workbook
        page.add_script_tag(path=sys.argv[1])
        for action in ["doExport('', 'all', 'xlsx')", "exportSeedXlsx()"]:
            wb = load_workbook(BytesIO(download(action)))
            header, *rows = list(wb[link_sheet].values)
            assert [(r[header.index(ident)], r[header.index(count)]) for r in rows] == [('n',30),('n',40)]
            if action == "exportSeedXlsx()":
                assert wb.worksheets[2]['F5'].value == 80 and wb.worksheets[2]['L5'].value == 'n'
    print(lang, 'CSV + XLSX OK' if len(sys.argv) > 1 else 'CSV OK')


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"))
    for lang in ['de', 'es']:
        page = browser.new_page(locale=lang, service_workers='block', reduced_motion='reduce')
        page.route('**/*', local_only)
        page.add_init_script("localStorage.bv_authed='1'")
        page.goto(URL)
        check(page, lang)
        page.close()
    browser.close()
