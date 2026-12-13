"""Run from repo root with Python Playwright and Chromium. No external requests."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

html = Path('index.html').read_text()
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'))
    for lang in ['de', 'es']:
        page = browser.new_page(locale=lang, service_workers='block', reduced_motion='reduce',
                                viewport={'width': 375, 'height': 750})
        page.set_default_timeout(3000)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('**/*', lambda route: route.fulfill(content_type='text/html', body=html)
                   if route.request.url == 'https://test.invalid/' else route.abort())
        page.add_init_script("localStorage.bv_authed='1'")
        page.goto('https://test.invalid/')
        js = page.evaluate
        assert not errors, errors
        js("""() => {
          S.seeds.m={id:'m',code:'M',crop:'Mangold',unit:'semillas',init:100};
          S.nursery.old={id:'old',crop:'Salat',out:'2024-05-01',sown:'2024-01-01'};
          S.lines['1-1'].plantings.push({crop:'Salat',share:'1/1'});
          S.lines['1-3'].plantings.push({crop:'Salat',share:'1/2'});
          V='nursery';render();nForm(null);
          $('#nf_seed').value='M';nSeedPick(true);
          $('#nf_seeds').value='50';$('#nf_tray').value='5';nSave(false);
          window.row=()=>nrows().find(r=>r.seedCode==='M');
          window.book=(key,count,share='1/1')=>({key,count,share});
        }""")
        assert js("sCalc(S.seeds.m).cur") == 50
        page.click('[data-a=nout]')
        assert page.locator('[name=line] option[value="1-1"]').evaluate("o=>o.disabled")
        page.fill('[name=usable]', '45')
        page.select_option('[name=line]', '1-3')
        assert page.input_value('[name=share]') == '1/2'
        page.fill('[name=count]', '25')
        page.click('#moreLine')
        page.locator('[name=line]').last.select_option('1-4')
        page.locator('[name=count]').last.fill('21')
        assert page.is_disabled('#transplant [type=submit]')
        page.locator('[name=count]').last.fill('20')
        assert js("sheet.scrollWidth<=sheet.clientWidth"), js("sheet.scrollWidth")
        assert ('Trasplantar' if lang == 'es' else 'Auspflanzen') in page.inner_text('#transplant')
        page.click('#transplant [type=submit]')
        assert js("row().remaining===0 && row().out===today()")
        assert js("S.lines['1-3'].plantings[1].count===25 && S.lines['1-4'].plantings[0].count===20")
        page.reload()
        assert js("nrows().find(r=>r.seedCode==='M').remaining") == 0
        js("""async () => {
          window.row=()=>nrows().find(r=>r.seedCode==='M');
          window.book=(key,count,share='1/1')=>({key,count,share});
          window.reject=async targets=>{
            const before=JSON.stringify(S);
            try{await saveTransplant(row(),45,today(),targets)}
            catch(e){if(JSON.stringify(S)===before)return}
            throw Error('Invalid booking accepted or partial write');
          };
          await reject([book('1-5',1)]);
          cur='1-4';openSheet('');sheetRender();
        }""")
        assert '20' in page.inner_text('.pl .ns')
        page.click('[data-a=harvest]')
        page.click('#dok')
        page.wait_for_function("S.lines['1-4'].history.length===1")
        assert js("row().remaining===0 && S.lines['1-4'].history[0].count===20")
        assert '20' in page.inner_text('.hist .ns')
        js("""async () => {
          applyData(JSON.parse((await snapshot()).json));
          if(row().remaining!==0)throw Error('restore');
          const id=row().id;
          S.nursery.b={...S.nursery[id],id:'b',seedCode:'',usable:undefined};
          window.row=()=>nrows().find(r=>r.id==='b');
          await reject([book('1-5',1),book('1-1',2)]);
          await reject([book('1-5',1,'1/2'),book('1-5',2,'1/2')]);
          await reject([book('1-3',1,'1/4')]);
          await reject([book('1-5',1.5)]);
          await saveTransplant(row(),45,today(),[book('1-5',25)]);
          if(row().remaining!==20||row().out)throw Error('partial');
          await reject([book('1-6',21)]);
          await saveTransplant(row(),45,today(),[book('1-6',20)]);
          if(row().remaining!==0)throw Error('second');
          S.nursery.c={...S.nursery.b,id:'c'};
          window.row=()=>nrows().find(r=>r.id==='c');
          await saveTransplant(row(),45,today(),[book('1-7',45)]);
        }""")
        assert js("row().remaining===0 && S.nursery.old.out==='2024-05-01'")
        assert js("sCalc(S.seeds.m).cur===50 && movesAll().length===0")
        js("""async () => {
          S.nursery.d={...S.nursery.b,id:'d'};
          window.row=()=>nrows().find(r=>r.id==='d');
          const writes=[];
          let conflict=true;
          window.__user={email:'test@example.invalid'};
          db={
            collection:col=>({doc:k=>({col,k})}),
            runTransaction:fn=>fn({
              get:async ({col,k})=>({data:()=>({u:conflict&&k==='1-9'?99:S[col][k].u})}),
              set:(ref,value)=>writes.push({ref,value})
            })
          };
          const targets=[book('1-8',25),book('1-9',20)];
          await reject(targets);
          if(writes.length)throw Error('Writes before conflict check');
          conflict=false;
          await saveTransplant(row(),45,today(),targets);
          if(writes.length!==3||row().remaining!==0)throw Error('transaction');
          for(const {ref,value} of writes){
            if(value.json!==JSON.stringify(S[ref.col][ref.k]))throw Error('cloud mismatch');
          }
          db=null;
          window.__user=null;
          V='nursery';render();nForm('d');
          if(document.querySelector('[data-a=ndel]'))throw Error('orphan risk');
          $('#nf_note').value='Test';nSave(false);
          if(!row().out||row().note!=='Test')throw Error('edit');
          cur='1-9';openSheet('');sheetRender();
        }""")
        page.on('dialog', lambda dialog: dialog.accept())
        page.click('[data-a=edpl]')
        page.click('#ddel')
        page.wait_for_function("row().remaining===20")
        assert js("sCalc(S.seeds.m).cur===50")
        assert not errors, errors
        print(lang, 'OK')
        page.close()
    browser.close()
