"use strict";
// Pure offline reader and inference for the two nearest-neighbour models.
function check(value, reason) { if (!value) throw new Error(reason); }
function csv(text) {
  const out=[]; let row=[], field="", quote=false;
  for(let i=0; i<=text.length; ++i) {
    const c=i===text.length ? "\n" : text[i];
    if(c==='"') {
      if(quote && text[i+1]==='"') { field+='"'; ++i; }
      else quote=!quote;
    } else if(!quote && (c===',' || c==='\n')) {
      row.push(field); field="";
      if(c==='\n') { if(row.length>1) out.push(row); row=[]; }
    } else if(c!=='\r') field+=c;
  }
  check(!quote && out.length>1,"CSV thiếu dữ liệu hoặc sai định dạng.");
  const header=out.shift(); header[0]=header[0].replace(/^\uFEFF/,"");
  check(new Set(header).size===header.length,"CSV trùng tên cột.");
  return out.map(r=>{
    check(r.length===header.length,"CSV không đủ cột.");
    const obj=Object.create(null);
    header.forEach((k,i)=>obj[k]=r[i]); return obj;
  });
}
const avg=xs=>xs.reduce((a,b)=>a+b,0)/xs.length;
const mean=rows=>rows[0].map((_,i)=>avg(rows.map(r=>r[i])));
const sub=(x,y)=>x.map((v,i)=>v-y[i]);
const analog=["tgs2602","mq3_1","mq135_2","mq3_2"];
function trial(raw,m) {
  check(m.schema==="robonose.dataset.v1" && m.mode==="HARDWARE" && m.status==="COMPLETE" &&
        m.export_finalized===true,"Cần một lượt HARDWARE v1 đã hoàn thành và chốt file.");
  const cfg=m.config;
  check(cfg && cfg.ads_lsb_v===0.0001875 && cfg.divider_factor===1 && cfg.sampling_hz===1 &&
        analog.every((v,i)=>cfg.channel_map?.["A"+i]===v),"Sai kênh ADC, hệ số hoặc nhịp đo.");
  const uid=/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i;
  check(uid.test(m.trial_id) && uid.test(m.session_id),"UUID không hợp lệ.");
  const rows=csv(raw);
  check(rows.every(r=>["trial_id","session_id","mode","schema"].every(k=>r[k]===m[k])),"CSV và metadata khác lượt hoặc phiên.");
  const sensors=analog.concat("bme688");
  const fields=analog.map(n=>n+"_voltage_v").concat("gas_resistance_ohm","humidity_pct");
  const flags=sensors.flatMap(n=>[n+"_valid",n+"_fresh"]).concat("new_data","gas_valid","heater_stable");
  let last=-1;
  function phase(name,n) {
    const start=rows.findIndex(r=>r.phase===name);
    const part=rows.filter(r=>r.phase===name);
    check(start>last && part.length===n && part.every((r,i)=>r===rows[start+i]),"Thiếu hoặc sai thứ tự pha "+name);
    last=start+n-1;
    return decode(part,name);
  }
  function decode(part,name){
    return part.map((r,i)=>{
      const fail="Dữ liệu không hợp lệ ở "+name+", seq "+r.seq;
      check(r.mono_s?.trim() && Number.isFinite(+r.mono_s) && (!i || Math.abs(+r.mono_s-part[i-1].mono_s-1)<=.1),fail);
      check(r.profile_id==="s3_bringup_300_100_t2h2p4.v1" && +r.pump_pwm_pct===80 &&
        r.air_path_commanded===(name==="RECOVERY"?"FILTERED_AIR":"SAMPLE"),fail);
      check(sensors.every(k=>r[k+"_status"]==="OK") && flags.every(k=>/^(true|1)$/i.test(r[k])) &&
        typeof r.quality_flags==="string" && !/ADC_LIMIT|NEGATIVE/.test(r.quality_flags),fail);
      const v=fields.map(k=>r[k]?.trim()? Number(r[k]):NaN);
      check(v.every(Number.isFinite) && v.slice(0,4).every(x=>x>0 && x<=5) && v[4]>0 && v[5]>=0 && v[5]<=100,fail);
      v[4]=Math.log(v[4]); return v;
    });
  }
const b=phase("BASELINE",60), e=phase("EXPOSURE",120);
  const start=rows.findIndex(r=>r.phase==="EXPOSURE"),zero=Number(rows[start].mono_s);
  check(zero>Number(rows.filter(r=>r.phase==="BASELINE").at(-1).mono_s),"Sai thứ tự thời gian hai pha.");
  const w=rows.slice(0,start).filter(r=>["BASELINE","WAIT_EXPOSURE"].includes(r.phase)&&+r.mono_s>=zero-30.000001&&+r.mono_s<zero);
  let pre=null;
  if(w.length>=24&&w.length<=30&&w.every((r,i)=>Math.abs((i+1===w.length?zero:+w[i+1].mono_s)-r.mono_s-1)<=.1)){
    try {pre=decode(w,"PRE_EXPOSURE")} catch(_){pre=null}
  }
  return {b,e,pre};
}
const quant=(xs,p)=>{
  const a=xs.slice().sort((x,y)=>x-y), j=(a.length-1)*p,l=Math.floor(j);
  return a[l]+(a[Math.ceil(j)]-a[l])*(j-l);
};
const med=a=>quant(a,.5);
const columns=xs=>xs[0].map((_,i)=>xs.map(r=>r[i]));
function features(key,v) {
  key=key.replace(/^K_/,"");
  if(key==="FUSE") return ["LOG","MSTD","PSTD"].flatMap(k=>features(k,v));
  const {b,e,pre}=v, tail=b.slice(-30);
  const base=(rows,fn)=>columns(rows).map((c,i)=>i===4?Math.log(fn(c.map(Math.exp))):fn(c));
  let ref,scale=[1,1,1,1,1,1];
  if(key==="D30"||key==="D60") ref=mean(key==="D30"?tail:b);
  else if(key==="LOG") ref=base(tail,avg);
  else if(["V1M","L3F36"].includes(key)) ref=base(tail,med);
  else {
    ref=base(["MSTD","ROB"].includes(key)?b:(pre||tail),med);
    scale=columns(b).map((c,i)=>{
      const u=avg(c),m=med(c);
      const s=["PMAD","ROB"].includes(key)?1.4826*med(c.map(y=>Math.abs(y-m))):Math.sqrt(avg(c.map(y=>(y-u)**2)));
      return Math.max(s,[.000375,.000375,.000375,.000375,.001,.05][i]);
    });
  }
  const x=e.map(r=>r.map((y,i)=>key==="LOG"&&[0,2,3].includes(i)?Math.log(y/ref[i]):(y-ref[i])/scale[i]));
  if(["L3F36","ROB"].includes(key)){
    const t=x.map((_,i)=>2*i/119-1),den=t.reduce((a,u)=>a+u*u,0);
    return columns(x).flatMap(c=>{
      const z=c.map((y,i)=>i===0||i===119?y:(c[i-1]+6*y+c[i+1])/8);
      return [0,30,60,90].map(j=>med(z.slice(j,j+30))).concat(quant(z,.9)-quant(z,.1),z.reduce((a,y,i)=>a+y*t[i],0)/den);
    });
  }
  return Array.from({length:8},(_,i)=>mean(x.slice(i*15,i*15+15))).flat();
}
function classify(model,view,m,hash) {
  check(!model.train_uuid.includes(m.trial_id)&&!model.train_sha256.includes(hash),"Lượt đã dùng huấn luyện. Hãy chọn một lượt mới.");
  const x=features(model.config.key,view), kernel=model.config.method==="rbf";
  check(x.length===model.center.length&&["nn","rbf"].includes(model.config.method),"Sai cấu hình.");
  const q=x.map((v,i)=>(v-model.center[i])*model.mult[i]);
  let scores=model.classes.map(()=>kernel?0:-Infinity);
  model.z.forEach((row,j)=>{
    const score=-row.reduce((a,v,i)=>a+(v-q[i])**2,0);
    if(kernel) {
      const w=Math.exp(score);
      model.alpha[j].forEach((v,i)=>{scores[i]+=w*v});
    } else scores[model.y[j]]=Math.max(score,scores[model.y[j]]);
  });
  if(kernel) scores=scores.map(s=>-Math.exp(-s));
  check(scores.every(Number.isFinite),"Điểm không hợp lệ.");
  return model.classes.map((name,i)=>({name,score:scores[i]})).sort((a,b)=>b.score-a.score);
}

