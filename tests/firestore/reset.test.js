'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {initializeTestEnvironment,assertSucceeds,assertFails}=require('@firebase/rules-unit-testing');
const {doc,getDocFromServer:get,setDoc,updateDoc,writeBatch,serverTimestamp:stamp,
  disableNetwork,enableNetwork,setLogLevel}=require('firebase/firestore');

test('Spark: admin, reauthentication, delay, atomic switch, offline writer and replay',async t=>{
  assert.match(process.env.FIRESTORE_EMULATOR_HOST||'',/^127\.0\.0\.1:\d+$/);
  setLogLevel('silent');
  const env=await initializeTestEnvironment({projectId:'demo-bioverde',
    firestore:{rules:readFileSync('../../firestore.rules','utf8')}});
  t.after(()=>env.cleanup());
  await env.clearFirestore();
  const client=(uid,auth_time=1)=>env.authenticatedContext(uid,{
    email:uid+'@example.org',firebase:{sign_in_provider:'password'},auth_time
  }).firestore();
  const control=(path,data)=>env.withSecurityRulesDisabled(c=>setDoc(doc(c.firestore(),path),data));
  const role=resetEnabled=>control('members/owner',{role:'admin',resetEnabled});
  const user=client('worker'),owner=client('owner');
  const next='0123456789abcdef0123456789abcdef';
  const start={previous:'legacy',next,started:stamp()};
  const state='meta/reset',challenge='resetChallenges/owner',event='resetEvents/'+next;
  const line={json:'{"plantings":[],"note":"old"}',u:1,by:'worker@example.org'};
  const path='datasets/'+next+'/lines/1-1';
  await role(false);
  await assertFails(setDoc(doc(owner,challenge),start));
  await role(true);
  await assertFails(setDoc(doc(user,'members/worker'),{role:'admin',resetEnabled:true}));
  await assertFails(setDoc(doc(user,'resetChallenges/worker'),start));
  await assertFails(setDoc(doc(owner,state),{generation:next,at:stamp()}));
  const ping={area:'fields',line:'1B-1',user:'worker@example.org',at:stamp()};
  await assertFails(setDoc(doc(user,'presence/owner'),ping));
  await assertFails(setDoc(doc(user,'presence/worker'),{...ping,user:'fake'}));
  await setDoc(doc(user,'presence/worker'),ping);
  await assertFails(get(doc(user,'presence/worker')));
  await assertSucceeds(get(doc(owner,'presence/worker')));
  await setDoc(doc(user,'lines/1-1'),line);
  await assertFails(setDoc(doc(user,path),line));
  await setDoc(doc(owner,challenge),start);
  await assertFails(updateDoc(doc(owner,challenge),{authTime:1,ready:stamp()}));
  await new Promise(r=>setTimeout(r,1200));
  const authTime=Math.floor(Date.now()/1000);
  const fresh=client('owner',authTime);
  await updateDoc(doc(fresh,challenge),{authTime,ready:stamp()});
  function commit(db,confirmation='BIOVERDE-01234567'){
    const b=writeBatch(db);
    b.set(doc(db,state),{generation:next,at:stamp()});
    b.set(doc(db,event),{previous:'legacy',uid:'owner',by:'owner@example.org',at:stamp(),mode:'all',confirmation});
    return b.commit();
  }
  await assertFails(commit(fresh));
  await disableNetwork(user);
  const pending=assertFails(setDoc(doc(user,'lines/1-1'),{...line,u:9}));
  await new Promise(r=>setTimeout(r,10100));
  await assertFails(commit(owner));
  await assertFails(commit(fresh,'BIOVERDE-12345678'));
  await assertFails(setDoc(doc(fresh,state),{generation:next,at:stamp()}));
  await role(false);
  await assertFails(commit(fresh));
  await role(true);
  await assertSucceeds(commit(fresh));
  await enableNetwork(user);
  await pending;
  assert.equal((await get(doc(user,state))).data().generation,next);
  await assertFails(get(doc(user,'lines/1-1')));
  assert.deepEqual((await get(doc(fresh,'lines/1-1'))).data(),line);
  await assertFails(setDoc(doc(fresh,'lines/1-1'),line));
  await assertFails(commit(fresh));
  assert.equal((await get(doc(user,path))).exists(),false);
  await setDoc(doc(user,path),line);
  await assertFails(setDoc(doc(fresh,challenge),{...start,previous:next}));
  // Run the actual app code in the emulator for a second switch and both downloads.
  const html=readFileSync('../../index.html','utf8');
  const app=html.slice(html.indexOf('const dataStores='),html.indexOf('function resetPanel()'));
  const operator={uid:'owner',email:'owner@example.org'};
  const context={
    generation:next,RO:false,VER:2,navigator:{onLine:true},crypto:globalThis.crypto,
    resetEnabled:true,account:()=>operator.uid,db:fresh,
    firebase:{auth:()=>({currentUser:operator}),firestore:{FieldValue:{serverTimestamp:stamp}}},
    operating:col=>context.db.collection('datasets/'+next+'/'+col)
  };
  // Firestore accepts plain objects only from the same JS realm as the SDK.
  function bindApp(){
    const load=Function(...Object.keys(context),app+'\nreturn {resetCall,resetExport}');
    return load(...Object.values(context));
  }
  const first=JSON.parse(await bindApp().resetExport(await fresh.doc(event).get()));
  assert.equal(first.lines['1-1'].note,'old');
  const {id}=await bindApp().resetCall({step:'begin'});
  await new Promise(r=>setTimeout(r,1200));
  const again=Math.floor(Date.now()/1000);
  context.db=client('owner',again);
  operator.getIdTokenResult=async()=>({claims:{auth_time:again}});
  const {counts,phrase}=await bindApp().resetCall({step:'prepare',id});
  assert.equal(counts.lines,1);
  await new Promise(r=>setTimeout(r,10100));
  const result=await bindApp().resetCall({step:'commit',confirm:true,id,mode:'all',code:phrase});
  assert.equal(result.generation,id);
  const second=JSON.parse(await bindApp().resetExport(await context.db.doc('resetEvents/'+id).get()));
  assert.equal(second.lines['1-1'].note,'old');
  await assertFails(setDoc(doc(user,path),line));
  await assertFails(setDoc(doc(fresh,challenge),{...start,previous:id,next}));
});
