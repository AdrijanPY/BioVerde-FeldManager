"""Offline admin UI with mock Firebase and simulated time. No remote endpoints."""
from playwright.sync_api import sync_playwright
from shutil import which
from mobile import URL, local_only

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'))
    for lang in ['de','es']:
        p = browser.new_page(locale=lang, viewport={'width':320, 'height':568},
                             has_touch=True, reduced_motion='reduce', service_workers='block')
        p.set_default_timeout(3500)
        errors = []
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.route('**/*',local_only)
        p.add_init_script("localStorage.bv_authed='1'")
        p.goto(URL)
        js=p.evaluate
        js("""()=>{
          window.__user={uid:'a',email:'admin@example.org'};
          window.calls=[];window.stopped=false;
          db={waitForPendingWrites:async()=>{},collection:name=>({
            orderBy(){return this},limit(){return this},get:async()=>[],
            where(){return this},onSnapshot(opts,cb){
              const row=(user,age)=>({data:()=>({user,area:'fields',line:'1B-2',
                at:{toMillis:()=>Date.now()-age}})});
              cb({docs:[row('first@example.org',100),row('expired@example.org',180000)],metadata:{}});
              return ()=>window.stopped=true
            }
          })};
          const auth=()=>({currentUser:{email:'admin@example.org',reauthenticateWithCredential:async()=>{},
            getIdToken:async()=>{}}});
          auth.EmailAuthProvider={credential:()=>({})};
          window.firebase={auth};
          resetCall=async data=>{
            calls.push(data);
            if(data.step==='begin')return {id:'a'};
            if(data.step==='prepare')return {phrase:'BIOVERDE-123',counts:{lines:2}};
            return {generation:'legacy'};
          };
          menu()
        }""")
        assert not p.locator('[data-a=teamLive],[data-a=resetPanel]').count()
        js('admin=true;menu()')
        assert not p.locator('[data-a=resetPanel]').count()
        p.tap('[data-a=teamLive]')
        assert '1B-2' in p.inner_text('#teamLive') and 'expired' not in p.inner_text('#teamLive')
        p.tap('#teamLive [data-a=close]')
        assert js('window.stopped')
        js('resetEnabled=true;menu()')
        p.tap('[data-a=resetPanel]')
        assert p.is_disabled('#nextReset') and p.input_value('#scope')=='keep'
        assert js('sheet.scrollWidth<=sheet.clientWidth')
        p.check('#resetPanel input')
        p.tap('#nextReset')
        p.fill('#authAgain','example')
        p.tap('#nextReset')
        p.fill('#phrase','BIOVERDE-123')
        assert p.is_disabled('#nextReset')
        p.fill('#phrase','wrong')
        js('const base=Date.now();Date.now=()=>base+11000')
        p.wait_for_timeout(350)
        assert p.is_disabled('#nextReset')
        p.fill('#phrase','BIOVERDE-123')
        assert not p.is_disabled('#nextReset')
        p.once('dialog',lambda d:d.dismiss())
        p.tap('#nextReset')
        assert js('calls.length')==2
        p.once('dialog',lambda d:d.accept())
        p.tap('#nextReset')
        assert js("calls[2].confirm && calls[2].mode==='keep' && !JSON.stringify(calls).includes('example')")
        # The tab can never write its old data to the new generation.
        js("""()=>{
          db={collection:path=>path};
          S.lines['1-1'].note='previous';persist();
          if(operating('lines')!=='lines')throw Error('legacy path');
          localStorage.bv_generation='a'.repeat(32);
        }""")
        p.reload()
        assert js("""()=>{
          db={collection:path=>path};
          return !S.lines['1-1'].note && operating('lines')==='datasets/'+ 'a'.repeat(32)+'/lines';
        }""")
        assert not errors,errors
        print(lang,'admin OK')
        p.close()
    browser.close()
