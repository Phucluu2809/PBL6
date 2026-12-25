// Run against the exported HTML. Only the DOM methods used by the report are stubbed.
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const assert = require('node:assert/strict')
const html = fs.readFileSync(path.join(__dirname,'../../docs/ROBONOSE_DOI_CHIEU_TUNG_MAU.html'),'utf8')
const elements = {}
const document = {getElementById(id) {
  return elements[id] ??= {value:({day:'19',query:'Tất cả',mode:'live'})[id]||'',style:{}}
}}
const script = html.split('<script>')[1].split('</script>')[0]
const run = vm.runInNewContext(script+'\n;({db, render, show(i,only){view=i;errors=only;render()}})',{document})
const {db,show} = run
const count = () => (elements.panel.innerHTML.match(/<tr>/g)||[]).length-1
const check = () => assert.doesNotMatch(elements.panel.innerHTML+elements.summary.innerHTML,/undefined|NaN|Infinity/)
let total=0,wrong=0
for (const [d,all,legal,first,triples,swaps,pairs,sets,liveSets] of [
  [4,48,15,4,24,17,4,180,32],[18,48,12,3,24,14,0,180,22],[19,144,34,6,144,62,9,1512,150]
]) {
  elements.day.value=String(d)
  elements.query.value='Tất cả'
  elements.day.onchange()
  const by=db.trial[d],daily=db.rows.filter(r=>r.day==d)
  for (const r of daily) {
    assert.equal(r.live,r.ref.every(k=>Date.parse(by[k].end)<Date.parse(by[r.q].start)))
    assert.equal(new Set([...r.ref,r.q]).size,4)
    assert.equal(Object.keys(r.pred).length,82)
  }
  for (const m of db.models) {
    elements.model.value=m
    elements.mode.value='all'
    show(0,false); check(); assert.equal(count(),all)
    total+=count()
    show(0,true); check()
    assert.equal(count(),daily.filter(r=>r.pred[m]!==r.true).length)
    wrong+=count()
    elements.mode.value='live'
    show(0,false); check(); assert.equal(count(),legal)
    for(const [i,n] of [[1,triples],[2,swaps],[3,pairs]]) {
      show(i,false); check(); assert.equal(count(),n)
    }
    show(4,false); check()
  }
  for(const [mode,n] of [['first',first],['latest',first],['live',legal],['all',all]]) {
    elements.mode.value=mode
    show(0,false); assert.equal(count(),n)
    show(5,false); check(); assert.equal(count(),82)
  }
  show(6,false); check(); assert.equal(count(),sets)
  elements.mode.value='live'
  show(6,false); check(); assert.equal(count(),liveSets)
}
elements.model.value='V4'
elements.query.value='P4'
show(0,true)
assert.equal(count(),9)
assert.match(elements.summary.innerHTML,/0\/9/)
elements.model.value='G'
show(0,true)
assert.equal(count(),7)
assert.match(elements.panel.innerHTML,/P3→P2/)
assert.equal(total,19680)
console.log('OK', total,'predictions,',wrong,'errors, 7 views, 3 sessions')
