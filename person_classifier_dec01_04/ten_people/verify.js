"use strict";
const fs=require("fs"), vm=require("vm"), assert=require("assert"),path=require("path");
const folder=process.argv[2];
const page=fs.readFileSync(path.join(folder,"01_MO_DEMO.html"),"utf8");
const script=id=>page.split('<script id="'+id+'"')[1].split('>').slice(1).join('>').split("</script>")[0];
class Node {
  constructor(){this.children=[];this.textContent=""}
  replaceChildren(){this.children=[];this.textContent=""}
  append(x){this.children.push(x)}
  insertRow(){const n=new Node();this.append(n);return n}
}
const ids=Object.fromEntries(Array.from(page.matchAll(/\bid="([^"]+)"/g),m=>[m[1],new Node()]));
ids.payload.textContent=script("payload");
const ctx=vm.createContext({document:{getElementById:id=>ids[id],createElement:()=>new Node()},crypto:globalThis.crypto,TextDecoder});
vm.runInContext(script("engine")+"\n"+script("ui"),ctx);
ids.run.onclick();
assert.strictEqual(ids.table.children[0].children.length,12);
console.log(ids.score.children.map(el=>el.textContent));
ids.test.onclick();
console.log(ids.status.textContent);
assert(ids.status.textContent.includes("220/220"));
const data=JSON.parse(ids.payload.textContent);
assert.strictEqual(data.outside.length,6);
for(const m of Object.values(data.models)) {
  assert.strictEqual(m.classes.length,10);
  for(const row of data.outside) {
    assert(!m.train_uuid.includes(row.meta.trial_id) && !m.train_sha256.includes(row.sha) && !m.classes.includes(row.label));
  }
}
// Exercise the button with a substitute fixture, without ranking any held-out person.
vm.runInContext("globalThis.backup=data.outside; data.outside=data.trials.slice(0,1); globalThis.modelsBefore=data.models;data.models={...data.models,M15E:data.models.M15Edev,M25:data.models.M25dev}",ctx);
ids.outsideWho.value="all";ids.outsideRun.onclick();
assert.strictEqual(ids.outsideTable.children[0].children.length,2);
vm.runInContext("data.outside=backup;data.models=modelsBefore",ctx);
const samples=JSON.parse(fs.readFileSync(path.join(folder,"classifier","manifest.json"),"utf8")).included;
for(const row of samples) {
  const raw=fs.readFileSync(path.join(folder,"data",row.source,"raw.csv"),"utf8");
  const meta=JSON.parse(fs.readFileSync(path.join(folder,"data",row.source,"metadata.json"),"utf8"));
  const view=ctx.trial(raw,meta);
  for(const id of ["M15E","M25"]){
    const model=data.models[id];
    assert.throws(()=>ctx.classify(model,view,meta,row.sha256),/huấn luyện/);
    const clone={...model,train_uuid:[],train_sha256:[]};
    const result=ctx.classify(clone,view,meta,row.sha256);
    assert.strictEqual(result[0].name,row.person);
    assert(Math.abs(result[0].score)<1e-18);
  }
}
console.log("292 full-model feature checks; 292 replay rejections OK");
(async()=>{
  const t=data.trials[0];
  ids.choice.value="M25";
  const source=path.join(folder,"data",samples.find(r=>r.uuid===t.meta.trial_id).source);
  ids.files.files=["raw.csv","metadata.json"].map(name=>new File([fs.readFileSync(path.join(source,name))],name));
  await ids.predict.onclick();
  assert(ids.result.textContent.includes("huấn luyện"),ids.result.textContent);
  // Use a model trained on the development subset to exercise new-sample UI with unseen raw.
  vm.runInContext("data.models.M25=data.models.M25dev",ctx);
  await ids.predict.onclick();
  assert(ids.result.textContent.includes(t.expected[1].predicted),ids.result.textContent);
  assert.strictEqual(ids.result.children.at(-1).children.length,11);
  console.log("New-sample interface logic OK");
})().catch(error=>{console.error(error);process.exitCode=1})
