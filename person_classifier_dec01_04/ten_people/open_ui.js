function showGroup(id,group) {
  const target=el(id);
  target.replaceChildren();
  try {
    const outside=group==="outside", who=el("outsideWho").value;
    const subset=data[group].filter(t=>!outside||who==="all"||who===t.label);
    const hits=[0,0];
    const rows=subset.map(t=>{
      const stamp=t.meta.started_at;
      const out=runCase(t,group==="trials");
      return [stamp.slice(8,10)+"/"+stamp.slice(5,7)+" "+stamp.slice(11,16),t.label,...out.map((x,i)=>{
        const ok=x.decision===(outside?"UNKNOWN":t.label);
        hits[i]+=Number(ok);
        return [x.display+(ok?" ✓":" ✕"),ok?"good":"bad"];
      })];
    });
    const p=document.createElement("p");
    p.textContent=(outside?"Từ chối đúng":"Xác nhận đúng tên")+" · M15E "+hits[0]+"/"+rows.length+"   ·   M25 "+hits[1]+"/"+rows.length;
    target.append(p);
    grid(id,["Thời gian","Nhãn thật","Kết luận M15E","Kết luận M25"],rows);
  } catch(e) {message(id,e.message,true)}
}
el("knownRun").onclick=()=>showGroup("knownTable","known");
el("outsideWho").onchange=()=>el("outsideTable").replaceChildren();
el("outsideRun").onclick=()=>showGroup("outsideTable","outside");
el("run").onclick=()=>showGroup("table","trials");
el("test").onclick=()=>{
  try{const z=verify(data);message("status","Đạt · "+z.n+"/480 điểm và "+z.count+"/48 kết luận khớp bản Python. Đây là kiểm tra phần mềm.");}
  catch(e){message("status",e.message,true)}
};
el("files").onchange=el("choice").onchange=()=>el("result").replaceChildren();
el("predict").onclick=async()=>{
  el("result").replaceChildren();
  try{
    const files=Array.from(el("files").files), model=data.models[el("choice").value];
    const raw=files.find(f=>f.name==="raw.csv"), meta=files.find(f=>f.name==="metadata.json");
    check(raw && meta && files.length===2,"Chọn đúng hai tệp raw.csv và metadata.json của cùng lượt.");
    check(raw.size<15000000 && meta.size<2000000,"Tệp vượt kích thước cho phép.");
    const buf=await raw.arrayBuffer(), m=JSON.parse(await meta.text());
    const sha=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",buf)),b=>b.toString(16).padStart(2,"0")).join("");
    check(!m.raw_sha256 || m.raw_sha256===sha,"Hash raw không khớp metadata.");
    const top=classify(model,trial(new TextDecoder("utf-8",{fatal:true}).decode(buf),m),m,sha);
    const out=decide(model,top);
    const p=document.createElement("p"); p.textContent="Kết luận · "+out.display;
    p.className=out.decision==="UNKNOWN"?"bad":"good"; el("result").append(p);
    const detail=document.createElement("p");
    detail.textContent="Giá trị kiểm tra "+out.rejection.toFixed(6)+" · Ngưỡng "+out.cutoff.toFixed(6)+". Chỉ xác nhận khi giá trị nhỏ hơn ngưỡng và không hòa điểm.";
    el("result").append(detail);
  }catch(e){message("result",e.message,true)}
};
