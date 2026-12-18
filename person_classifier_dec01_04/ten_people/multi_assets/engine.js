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
const floor6=[.000375,.000375,.000375,.000375,.001,.05];
const subtract=(rows,ref)=>rows.map(row=>sub(row,ref));
const dot=(x,y)=>x.reduce((a,v,i)=>a+v*y[i],0);
const rms=x=>Math.sqrt(dot(x,x)/x.length);
const diff=(a,k)=>a.slice(k).map((r,i)=>sub(r,a[i]));
const center=a=>subtract(a,mean(a));
const chunks=(a,n,reduce)=>Array.from({length:a.length/n},(_,i)=>columns(a.slice(i*n,(i+1)*n)).map(c=>reduce(c)));
function shape(a,d){
  const x=center(a),s=columns(x).map((c,i)=>Math.max(rms(c),floor6[i]/d));
  return x.map(r=>r.map((v,i)=>v/s[i]));
}
function input(v,temporal){
  const ref=columns(v.b.slice(-30)).map(med), pre=columns(v.pre||v.b.slice(-30)).map(med);
  if(temporal){
    const x=chunks(v.e,2,avg);
    return x.map((r,i)=>[...sub(r,ref),...sub(r,pre),...sub(r,x[Math.max(0,i-1)])]);
  }
  const w=chunks(v.e,10,med);
  const x=[...subtract(w,ref).flat(),...subtract(w,pre).flat(),...shape(w,1).flat()];
  for(const k of [1,5,15]){
    const a=diff(v.e,k);
    x.push(...columns(a).map(c=>avg(c.map(Math.abs))),...columns(center(a)).map(rms),...mean(a));
  }
  for(const a of [center(w),diff(w,1),diff(v.e,1)]){
    const z=columns(shape(a,4));
    for(let i=0;i<6;i++)for(let j=i+1;j<6;j++) x.push(dot(z[i],z[j])/a.length);
  }
  return x;
}
function conv(x,n,key,d){
  return x.map((row,t)=>n[key+".weight"].map((out,i)=>{
    let sum=n[key+".bias"][i];
    for(let k=0;k<5;k++){
      const r=x[t+(k-2)*d];if(!r)continue;
      for(let c=0;c<r.length;c++) sum+=r[c]*out[c][k];
    }
    return Math.tanh(sum);
  }));
}
function calc(m,v){
  if(m.key==="TCN"){
    const z=input(v,true).map(r=>r.map((y,i)=>Math.asinh(y/m.amplitude[i])));
    return mean(m.nets.map(n=>{
      const a=conv(z,n,"proj",1), c=conv(a,n,"context",2);
      const y=a.map((r,i)=>r.map((u,j)=>u+c[i][j]));
      const features=columns(y).flatMap(col=>[0,15,30,45].map(i=>avg(col.slice(i,i+15))).concat(Math.max(...col)));
      return n["out.weight"].map((w,i)=>dot(w,features)+n["out.bias"][i]);
    }));
  }
  const x=input(v,false).map((y,i)=>Math.max(-4,Math.min(4,(y-m.center[i])/m.scale[i])));
  if(m.key==="Forest"){
    return mean(m.trees.map(tree=>{
      let j=0;
      while(tree[j].length===4){
        const [i,t,l,r]=tree[j];
        j=Math.fround(x[i])<=t?l:r;
      }
      return tree[j][0];
    }));
  }
  if(m.key==="Fisher")return columns(m.coef).map((c,i)=>dot(x,c)+m.bias[i]);
  if(m.key==="Pair"){
    const vals=m.gallery.map(g=>{
      const diff=x.map((v,i)=>Math.abs(v-g[i])),a=[];
      for(const [lo,hi,d] of [[0,72,6],[72,144,6],[144,216,6],[216,270,6],[270,315,15]]){
        for(let j=0;j<d;j++){
          let sum=0;
          for(let i=lo+j;i<hi;i+=d)sum+=diff[i];
          a.push(Math.log1p(sum*d/(hi-lo)));
        }
      }
      return Math.exp(2*(dot(a,m.beta)+m.intercept));
    });
    return columns(m.votes).map(c=>Math.log(dot(c,vals))/2);
  }
  check(m.key==="MKL","Sai model");
  const vals=m.gallery.map(g=>{
    let h=0;
    for(const [lo,hi,w] of [[0,72,.27],[72,144,.23],[144,216,.15],[216,270,.20],[270,315,.15]]){
      let d=0;
      for(let i=lo;i<hi;i++)d+=(x[i]-g[i])**2;
      d/=hi-lo;
      h+=w*(.7*Math.exp(-.5*d)+.3*Math.exp(-2*d));
    }
    return h;
  });
  return columns(m.alpha).map(col=>dot(vals,col));
}
function classify(m,view,meta,hash){
  check(!m.train_uuid.includes(meta.trial_id)&&!m.train_sha256.includes(hash),"Mẫu đã dùng để huấn luyện.");
  const values=calc(m,view);
  check(values.length===10&&values.every(Number.isFinite),"Điểm không hợp lệ.");
  return m.classes.map((name,i)=>({name,score:values[i]})).sort((a,b)=>b.score-a.score);
}
function decide(m,r){
  const rejection=r[0].score-r[1].score,decision=rejection>m.cutoff?r[0].name:"UNKNOWN";
  return {decision,display:decision==="UNKNOWN"?"Người lạ":decision,rejection,cutoff:m.cutoff};
}
function verify(data){
  let n=0,count=0,error=0;
  for(const t of data.known.concat(data.outside)){
    const view=trial(t.raw,t.meta);
    for(const [key,m] of Object.entries(data.models)){
      const ref=t.expected[key],rank=classify(m,view,t.meta,t.sha);
      const result=decide(m,rank);
      check(result.decision===ref.decision&&result.display===ref.display,"Kết luận khác Python");count++;
      rank.forEach((v,k)=>{
        check(v.name===ref.ranking[k].person,"Thứ hạng khác Python");
        error=Math.max(error,Math.abs(v.score-ref.ranking[k].score));n++;
      });
    }
  }
  check(error<1e-8&&n===650&&count===65,"Sai số vượt giới hạn");
  return {n,count,error};
}

