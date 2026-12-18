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
const data=JSON.parse(ids.payload.textContent);
ids.outsideWho.value="all";ids.choice.value="K_L3F36";
for(const [button,table,n] of [["knownRun","knownTable",7],["outsideRun","outsideTable",6],["run","table",11]]){
  ids[button].onclick();
  assert.strictEqual(ids[table].children[1].children.length,n+1);
  console.log(ids[table].children[0].textContent);
}
ids.test.onclick();
assert(ids.status.textContent.includes("3600/3600"),ids.status.textContent);
console.log(ids.status.textContent);
for(const t of data.outside){
  for(const m of Object.values(data.models)){
    assert(!m.classes.includes(t.label) && !m.train_uuid.includes(t.meta.trial_id) && !m.train_sha256.includes(t.sha));
  }
}
(async()=>{
  let n=0;
  for(const group of ["known","outside"]){
    const foldername=group==="known"?"TEST_18_12":"TEST_3_NGUOI";
    const dirs=group==="known"?fs.readdirSync(path.join(folder,foldername)):JSON.parse(fs.readFileSync(path.join(folder,foldername,"manifest.json"),"utf8")).held_out.map(r=>r.source);
    for(const dir of dirs){
      const root=path.join(folder,foldername,dir);
      if(!fs.statSync(root).isDirectory()) continue;
      const uid=JSON.parse(fs.readFileSync(path.join(root,"metadata.json"),"utf8").replace(/^\uFEFF/,"")).trial_id;
      const sample=data[group].find(t=>t.meta.trial_id===uid);
      ids.files.files=["raw.csv","metadata.json"].map(name=>new File([fs.readFileSync(path.join(root,name))],name));
      for(const [key,ref] of Object.entries(sample.expected)){
        ids.choice.value=key;
        await ids.predict.onclick();
        assert.strictEqual(ids.result.children[0]?.textContent,"Kết luận · "+ref.display,key+" "+uid+" "+ids.result.textContent);
        n++;
      }
    }
  }
  assert.strictEqual(n,195);
  console.log("195/195 file-input decisions OK");
})().catch(e=>{console.error(e);process.exitCode=1})
