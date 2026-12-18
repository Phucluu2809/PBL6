const data=JSON.parse(ids.payload.textContent);
ids.outsideWho.value="all";
for(const [button,table,n] of [["knownRun","knownTable",7],["outsideRun","outsideTable",6],["run","table",11]]){
  ids[button].onclick();
  assert.strictEqual(ids[table].children[1].children.length,n+1);
  console.log(ids[table].children[0].textContent);
}
ids.test.onclick();
assert(ids.status.textContent.includes("480/480"),ids.status.textContent);
console.log(ids.status.textContent);
for(const t of data.outside){
  for(const m of Object.values(data.models)){
    assert(!m.classes.includes(t.label) && !m.train_uuid.includes(t.meta.trial_id) && !m.train_sha256.includes(t.sha));
  }
}
(async()=>{
  const rows=JSON.parse(fs.readFileSync(path.join(folder,"TEST_3_NGUOI","manifest.json"),"utf8")).held_out;
  for(const row of rows){
    ids.files.files=["raw.csv","metadata.json"].map(name=>new File([fs.readFileSync(path.join(folder,"TEST_3_NGUOI",row.source,name))],name));
    for(const name of ["M15E","M25"]){
      ids.choice.value=name;
      await ids.predict.onclick();
      assert.strictEqual(ids.result.children[0].textContent,"Kết luận · Người lạ");
    }
  }
  console.log("12/12 file-input decisions OK");
})().catch(e=>{console.error(e);process.exitCode=1})
