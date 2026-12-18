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
  const b=phase("BASELINE",60).slice(-30), e=phase("EXPOSURE",120), r=phase("RECOVERY",60);
  const baseline=mean(b);
  const med=baseline.map((_,i)=>{const v=b.map(a=>a[i]).sort((a,b)=>a-b);return (v[14]+v[15])/2;});
  const level=Array.from({length:8},(_,i)=>mean(e.slice(i*15,i*15+15)));
  const tail=mean(level.slice(6));
  return {level, response:level.map(a=>sub(a,baseline)),
    rise:[sub(mean(level.slice(0,2)),med), sub(mean(level.slice(2,6)),med),sub(tail,med),sub(mean(r.slice(-30)),tail)]};
}
function classify(model,view,m,hash) {
  check(!model.train_uuid.includes(m.trial_id) && !model.train_sha256.includes(hash),
    "Lượt này đã dùng để huấn luyện. Hãy chọn mẫu mới hoặc dùng phần Demo.");
  const x=model.config.parts.flatMap(([k,cols])=>view[k].flatMap(row=>Array.from(cols,c=>row[+c])));
  check(x.length===model.center.length && model.config.method==="nn","Sai phiên bản model.");
  const q=x.map((v,i)=>(v-model.center[i])*model.mult[i]);
  const scores=model.classes.map(()=>-Infinity);
  model.z.forEach((row,j)=>{
    const score=-row.reduce((a,v,i)=>a+(v-q[i])**2,0);
    const index=model.y[j]; scores[index]=Math.max(score,scores[index]);
  });
  check(scores.every(Number.isFinite),"Điểm không hợp lệ.");
  return model.classes.map((name,i)=>({name,score:scores[i]})).sort((a,b)=>b.score-a.score);
}
function demo(data) {
  return data.trials.map(t=>{
    const view=trial(t.raw,t.meta);
    return {uuid:t.meta.trial_id,truth:t.label, results:["M15","M25"].map(id=>classify(data.models[id+"dev"],view,t.meta,t.sha))};
  });
}
function verify(data) {
  const rows=demo(data);
  check(rows.length===10 && new Set(rows.map(r=>r.uuid)).size===10,"Sai danh sách thử.");
  let n=0,error=0;
  rows.forEach((row,i)=>row.results.forEach((ranking,j)=>{
    const saved=data.trials[i].expected[j];
    check(ranking.length===9 && row.truth===saved.true && row.uuid===saved.uuid,"Sai mẫu hoặc nhãn.");
    ranking.forEach((v,k)=>{
      check(v.name===Object.keys(saved.ranking)[k],"Thứ hạng khác bản Python.");
      error=Math.max(error,Math.abs(saved.ranking[v.name]-v.score)); n++;
    });
  }));
  check(n===180 && error<1e-9,"Điểm khác bản Python.");
  return {n,error};
}
