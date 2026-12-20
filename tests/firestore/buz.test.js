'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {initializeTestEnvironment}=require('@firebase/rules-unit-testing');
const {setLogLevel}=require('firebase/firestore');

test('BUZ: unchanged Firestore envelope, conflicting direct sowings and harvest',async t=>{
  assert.match(process.env.FIRESTORE_EMULATOR_HOST||'',/^127\.0\.0\.1:\d+$/);
  setLogLevel('silent');
  const env=await initializeTestEnvironment({projectId:'demo-bioverde',
    firestore:{rules:readFileSync('../../firestore.rules','utf8')}});
  t.after(()=>env.cleanup());
  await env.clearFirestore();
  const html=readFileSync('../../index.html','utf8');
  const extract=(a,b)=>html.slice(html.indexOf(a),html.indexOf(b,html.indexOf(a)));
  const functions=extract('const lotOf=', 'function nurseryOrigin')+
    extract('function newPlantId()', 'function sourceInputs')+
    extract('async function commitPlantings(', 'const numOf=')+
    extract('function directMoves()', 'function sLevel(');
  const client=env.authenticatedContext('worker',{email:'w@example.org'}).firestore();
  const generation='b'.repeat(32);
  await env.withSecurityRulesDisabled(c=>c.firestore().doc('meta/reset').set({generation}));
  const operating=col=>client.collection('datasets/'+generation+'/'+col);
  const seeds={one:{id:'one',code:'T',crop:'Tomate',lot:'7',unit:'g',init:3,u:1}};
  const who=()=>'w@example.org';
  const wrap=row=>({json:JSON.stringify(row),u:row.u,by:who()});
  await operating('seeds').doc('one').set(wrap(seeds.one));
  const initial={seeds,lines:{},moves:{}};
  for(const i of [1,2])initial.lines['1-'+i]={zone:'1',line:i,plantings:[],history:[],u:0};
  function device(){
    const S=structuredClone(initial);
    const globals={S,window:{__user:true},db:client,who,operating,DS:()=>S,rawNursery:()=>[],
      persist:()=>true,lenOf:()=>8,shareF:()=>.5,BEDW:.3,t:v=>v};
    return Function(...Object.keys(globals),functions+
      'return {S,commitPlantings,seedSnapshot,planting,yieldParts,sCalc} ')(...Object.values(globals));
  }
  function sow(d,key){
    const s=d.S.seeds.one,line=d.S.lines[key];
    const p=d.planting(line,'Tomate','1/2','2025-01-01','','Wächst',
      {...d.seedSnapshot(s),type:'direct',used:2.125,sown:'2025-01-01'});
    return d.commitPlantings([['lines',key,{...line,u:2,plantings:[p]}],['seeds','one',{...s,u:2}]]);
  }
  const first=device(),other=device();
  await sow(first,'1-1');
  await assert.rejects(sow(other,'1-2'),/Daten geändert/);
  assert.equal((await operating('lines').doc('1-2').get()).exists,false);
  const ref=operating('lines').doc('1-1');
  const read=async()=>JSON.parse((await ref.get()).get('json'));
  const row=await read(),p=row.plantings.pop();
  assert.equal(p.id,first.S.lines['1-1'].plantings[0].id);
  assert.equal(first.sCalc(first.S.seeds.one).cur,0.875);
  row.history.push({...p,done:'2025-02-10',yield:'4 kg',...first.yieldParts('4 kg')});
  row.u++;
  await ref.set(wrap(row));
  other.S.lines['1-1']=await read();
  assert.equal(other.sCalc(other.S.seeds.one).cur,0.875);
  assert.equal(other.S.lines['1-1'].history[0].id,p.id);
  assert.equal(other.S.lines['1-1'].history[0].origin.lot,'7');
});
