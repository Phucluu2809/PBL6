'use strict';
const $ = id => document.getElementById(id);
function el(tag, text, cls = '') {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = cls;
  return node;
}
const date = t => t.time.slice(0,10).split('-').reverse().join('/')+' '+t.time.slice(11,19);
const pretty = t => date(t)+' · '+t.name;
const control = t => /(^|[\s_-])(cf|coffee|cafe|cà phê|blank)([\s_-]|$)/i.test(t.name);
let rows = [], revision = 0, busy = false, pendingPoll = false, processed = '';
let refs = [], queries = [], problem = '';
const channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('robonose.j3.preview') : null;

async function api(url, payload) {
  const response = await fetch(url, payload ? {method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify(payload)} : {});
  const value = await response.json();
  if (!response.ok) throw Object.assign(Error(value.error), {status:response.status});
  return value;
}

function filter() {
  const session = $('session').value, word = $('search').value.toLowerCase().trim();
  for (const {t,row} of rows) {
    row.hidden = !!((session && t.session!==session) ||
      !(pretty(t)+' '+t.time+' '+t.id+' '+t.session).toLowerCase().includes(word));
  }
  $('visible').textContent = rows.filter(r=>!r.row.hidden).length+' mẫu đang hiện';
  $('preset').disabled = !session || !rows.some(r=>r.t.session===session && r.t.preset);
}

function update() {
  revision++;
  if (processed) channel?.postMessage(null);
  processed = '';
  $('output').replaceChildren();
  $('preview').replaceChildren();
  $('live').textContent = '';
  refs = rows.filter(r=>r.role.value==='ref');
  queries = rows.filter(r=>r.role.value==='query');
  const labels = new Set(refs.map(r=>r.input.value.trim()).filter(Boolean));
  $('names').replaceChildren(...Array.from(labels,k=>new Option(k,k)));
  $('counts').textContent = labels.size+' người · '+refs.length+' ứng viên chuẩn · '+queries.length+' mẫu thử';
  $('selected').replaceChildren(...[...refs,...queries].map(r=>{
    const chip = el('button',(r.role.value==='ref'?r.input.value:'Thử')+' · '+r.t.name+' ×');
    chip.title = 'Bỏ chọn '+pretty(r.t);
    chip.onclick = ()=>{r.set('skip');update()};
    return chip;
  }));
  problem = refs.some(r=>!r.input.value.trim() || r.input.value.trim()==='?')?'Điền tên người cho từng mẫu chuẩn.':
    labels.size<2?'Chọn chuẩn cho ít nhất hai người khác tên.':
    !$('segments').value || !$('segments').validity.valid?'Nhập số đoạn nguyên từ 6 đến 120.':'';
  $('status').textContent = problem || (!queries.length && !$('follow').checked?'Chọn mẫu thử hoặc bật tự chấm lượt đang đo.':'');
  setBusy(busy);
}

function setBusy(flag) {
  busy = flag;
  $('run').disabled = busy || !!problem || !queries.length;
  $('run').textContent = 'Chấm '+queries.length+' mẫu đã lưu →';
}

function makeRow(t, previous) {
  const row = el('div','','row'), info = el('div',t.name);
  info.append(el('small',date(t)+' · '+t.session.slice(0,8)+' / '+t.id.slice(0,8)));
  if (control(t)) info.append(el('small','Có thể là mẫu đối chứng','weak'));
  const role = el('select',''), input = el('input','');
  role.setAttribute('aria-label','Vai trò '+pretty(t));
  role.add(new Option('Bỏ qua','skip'));
  role.add(new Option('Chuẩn','ref'));
  role.add(new Option('Thử','query'));
  input.setAttribute('aria-label','Tên người '+pretty(t));
  input.setAttribute('list','names');
  input.placeholder = 'Tên người';
  input.maxLength = 48;
  const key = t.name.split(/[_\s0-9]/)[0];
  const known = new Map([['duong','Dương'],['duongggg','Dương'],['phuc','Phúc'],['tai','Tài'],['luan','Luân']]);
  input.value = previous?.input.value ?? (t.preset && t.preset!=='?'?t.preset:known.get(key.toLowerCase())||key);
  function set(value) {
    role.value = value;
    row.dataset.role = value;
    input.hidden = input.disabled = value!=='ref';
  }
  set(previous?.role.value || 'skip');
  role.onchange = ()=>{set(role.value);update()};
  input.oninput = update;
  row.append(role,info,input);
  return {t,row,input,role,set};
}

async function refresh() {
  try {
    const data = await api('/api/l2'), prev = $('session').value;
    const before = new Map(rows.map(r=>[r.t.id,r]));
    const groups = [...new Set(data.map(t=>t.session))];
    $('session').replaceChildren(new Option('Tất cả phiên · '+data.length+' mẫu',''),...groups.map(k=>{
      const g=data.filter(t=>t.session===k);
      return new Option(date(g[g.length-1])+' · '+g.length+' mẫu · '+k.slice(0,8),k);
    }));
    $('session').value = groups.includes(prev)?prev:'';
    rows = data.map(t=>makeRow(t,before.get(t.id)));
    $('rows').replaceChildren(...rows.map(r=>r.row));
    filter();
    update();
    if (!data.length) $('status').textContent = 'Chưa có mẫu phần cứng đã xuất xong.';
  } catch(e) { $('status').textContent=e.message }
}

function show(value, liveId) {
  const out = liveId ? $('preview') : $('output');
  out.replaceChildren();
  const find = id => rows.find(r=>r.t.id===id)?.t;
  const valid = value.results.filter(q=>!q.error);
  out.append(el('h3',liveId?'Kết quả tạm · '+liveId.slice(0,8):'Đã chấm '+valid.length+'/'+value.results.length+' mẫu'));
  for (const [name,v] of Object.entries(value.selected)) {
    out.append(el('small',name+' · '+pretty(find(v.trial_id))+' · Q '+v.Q+(v.weak?' (yếu)':''),'line'));
  }
  for (const q of value.results) {
    const t=find(q.trial_id), label=t?pretty(t):'Lượt '+q.trial_id.slice(0,8);
    if(q.error) { out.append(el('div',label+' · '+q.error,'line weak')); continue }
    const box=el('details',''),head=el('summary',label);
    head.append(el('strong',' → '+q.winner));
    head.append(el('small','Q '+q.Q+' · '+Object.entries(q.votes).map(([k,v])=>k+' '+v).join(' / ')));
    const notes = [q.mixed && 'Khác phiên hoặc lần khởi động', q.early && 'Đo trước chuẩn',
      q.weak && 'Tín hiệu yếu', t && control(t) && 'Có thể là mẫu đối chứng',
      q.exposure<120 && 'Exposure ngắn'].filter(Boolean);
    if(notes.length)head.append(el('small',notes.join(' · '),'weak'));
    box.append(head,el('small','Nền '+q.baseline+' điểm · Exposure '+q.exposure+' điểm'));
    for(const p of q.pairs)box.append(el('p',p.left+' / '+p.right+' · '+(p.margin===0?'Gần hòa':(p.margin>0?p.left:p.right)+' +'+Math.abs(p.margin).toFixed(4))));
    box.append(el('small','Quy tắc quyết định · '+q.rule));
    out.append(box);
  }
}

async function run(liveId) {
  if (busy || problem) return;
  const rev=revision, target=liveId?$('live'):$('status');
  const choices=Object.fromEntries(refs.map(r=>[r.t.id,r.input.value.trim()]));
  if (!liveId) for(const r of queries) choices[r.t.id]='?';
  setBusy(true);
  target.textContent='Đang chấm…';
  $(liveId?'preview':'output').replaceChildren();
  try {
    const value=await api('/api/l2',{segments:Number($('segments').value),choices,live_trial_id:liveId});
    if(rev!==revision)return;
    show(value,liveId);
    if(liveId) {
      processed=liveId;
      const q=value.results.find(r=>r.trial_id===liveId);
      const text=q.error?'J3 · '+q.error:'J3 tạm tính · '+q.winner+' · Q '+q.Q+
        (q.mixed?' · Khác phiên':'')+(q.weak?' · Tín hiệu yếu':'')+' · Xem chi tiết ở mục 07';
      channel?.postMessage({id:liveId,text});
    }
    target.textContent='';
  } catch(e) {
    if(rev===revision) {
      target.textContent=e.message;
      if (liveId && e.status!==409) processed=liveId;
    }
  } finally { setBusy(false) }
}

async function poll() {
  if (!$('follow').checked || busy || pendingPoll || problem) return;
  pendingPoll=true;
  const rev=revision;
  try {
    const current=await api('/api/l2/live');
    if(rev!==revision || busy)return;
    if(current.trial_id && current.trial_id!==processed) $('preview').replaceChildren();
    if(current.ready && current.trial_id!==processed) await run(current.trial_id);
    else if(!current.ready) $('live').textContent='Đang chờ hết Exposure · '+(current.phase||'Chưa mở phiên');
  } catch(e) { if(rev===revision)$('live').textContent=e.message }
  finally { pendingPoll=false }
}

$('session').onchange=filter;
$('search').oninput=filter;
$('segments').oninput=update;
$('clear').onclick=()=>{rows.forEach(r=>r.set('skip'));update()};
$('rest').onclick=()=>{rows.filter(r=>!r.row.hidden && r.role.value==='skip').forEach(r=>r.set('query'));update()};
$('preset').onclick=()=>{
  const seen=new Set();
  for(const r of [...rows].reverse()) {
    if(r.t.session!==$('session').value)continue;
    const name=r.t.preset;
    if(name && name!=='?' && !seen.has(name)) {
      r.input.value=name;
      r.set('ref');
      seen.add(name);
    } else r.set('query');
  }
  update();
};
$('follow').onchange=()=>{update();poll()};
$('refresh').onclick=refresh;
$('run').onclick=()=>run();
setInterval(poll,1000);
refresh();
