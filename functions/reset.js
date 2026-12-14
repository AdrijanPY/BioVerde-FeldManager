'use strict';
const {randomBytes,createHash} = require('node:crypto');
const {gzipSync,gunzipSync} = require('node:zlib');
const {HttpsError} = require('firebase-functions/v2/https');
const hash = text => createHash('sha256').update(text).digest('hex');
const collections = ['lines','nursery','seeds','moves'];
function check(ok,reason,code='failed-precondition'){
  if(!ok) throw new HttpsError(code,reason);
}
async function snapshot(tx,db,generation){
  const base = generation==='legacy' ? db : db.doc('datasets/'+generation);
  const data={v:2}, counts={};
  for(const key of collections){
    const rows=await tx.get(base.collection(key));
    data[key]=Object.create(null);
    counts[key]=0;
    for(const doc of rows.docs){
      const row=JSON.parse(doc.get('json'));
      check(row && (key==='lines' ? Array.isArray(row.plantings) : row.id===doc.id),'invalid-row');
      data[key][doc.id]=row;
      if(!row.del)counts[key]++;
    }
  }
  const json=JSON.stringify(data);
  return {data,json,counts,digest:hash(json)};
}
// Keep the stock ledger balanced after removing the sowing rows.
function carry(tx,base,data,actor,now){
  const debits=new Map();
  for(const r of Object.values(data.nursery)){
    if(r.del || !r.seedCode)continue;
    const qty=parseFloat(String(r.used).replace(',','.'))||0;
    debits.set(r.seedCode,(debits.get(r.seedCode)||0)+qty);
  }
  for(const [code,qty] of debits){
    if(!qty)continue;
    const id=randomBytes(6).toString('hex');
    check(!data.moves[id] && Number.isFinite(qty) && qty>0,'invalid-stock');
    data.moves[id]={id,code,qty,date:new Date(now).toISOString().slice(0,10),
      type:'Salida',reason:'BioVerde · Reset · Aussaaten / Siembras',by:actor.email,u:now};
  }
  let count=0;
  for(const key of ['seeds','moves']){
    for(const [id,row] of Object.entries(data[key])){
      const json=JSON.stringify(row);
      check(++count<=490 && json.length<20000,'capacity');
      tx.create(base.collection(key).doc(id),{json,u:row.u||0,by:actor.email});
    }
  }
}
exports.reset = async function reset(db,actor,input,clock=Date.now){
  const {uid,auth_time:authTime}=actor;
  const {step,mode,id,code}=input||{};
  const state=db.doc('meta/reset'), challenge=db.doc('resetChallenges/'+uid);
  return db.runTransaction(async tx=>{
    const role=await tx.get(db.doc('members/'+uid));
    check(role.get('role')==='admin' && role.get('resetEnabled')===true,'admin','permission-denied');
    const generation=(await tx.get(state)).get('generation')||'legacy';
    const previous=(await tx.get(challenge)).data();
    const now=clock();
    if(step==='begin'){
      check(['keep','all'].includes(mode) && input.generation===generation,'scope');
      check(!previous || now-previous.started>=10000,'wait');
      const id=randomBytes(16).toString('hex');
      tx.set(challenge,{generation,mode,id,started:now});
      return {id};
    }
    check(previous && previous.id===id && previous.generation===generation,'stale');
    check(authTime*1000>previous.started && now-previous.started<300000,'reauth');
    const backup=db.doc('resetBackups/'+id);
    if(step==='prepare'){
      check(!previous.ready,'stale');
      const {json,digest,counts}=await snapshot(tx,db,generation);
      const d=gzipSync(json).toString('base64');
      check(d.length<=900000,'capacity');
      const phrase='BIOVERDE-'+randomBytes(4).toString('hex').toUpperCase();
      tx.create(backup,{z:1,d,hash:digest,generation,uid,at:now});
      tx.update(challenge,{ready:clock(),digest,phrase,counts,authTime});
      return {phrase,counts,mode:previous.mode};
    }
    check(step==='commit' && previous.ready && previous.authTime===authTime &&
      code===previous.phrase && input.confirm===true && previous.mode===mode,'confirmation');
    check(now-previous.ready>=10000,'wait');
    const saved=(await tx.get(backup)).data();
    check(saved && hash(gunzipSync(Buffer.from(saved.d,'base64')))===previous.digest,'backup');
    const {data,digest}=await snapshot(tx,db,generation);
    check(digest===previous.digest,'changed','aborted');
    if(mode==='keep')carry(tx,db.doc('datasets/'+id),data,actor,now);
    const event={uid,by:actor.email,at:now,mode,previous:generation,generation:id,
      backupHash:digest,counts:previous.counts};
    tx.create(db.doc('resetEvents/'+id),event);
    tx.set(state,{generation:id,at:now});
    tx.delete(challenge);
    return {generation:id};
  });
};
