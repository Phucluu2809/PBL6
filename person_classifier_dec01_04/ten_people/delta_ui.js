function showGroup(id,group){
  const target=el(id),key=el("choice").value;
  target.replaceChildren();
  try{
    const outside=group==="outside",who=el("outsideWho").value;
    let hits=0,top=0;
    const rows=data[group].filter(t=>!outside||who==="all"||who===t.label).map(t=>{
      const stamp=t.meta.started_at, m=data.models[key+(group==="trials"?"dev":"")];
      const ranking=classify(m,trial(t.raw,t.meta),t.meta,t.sha), out=decide(m,ranking);
      const ok=out.decision===(outside?"UNKNOWN":t.label);
      hits+=Number(ok);top+=Number(ranking[0].name===t.label);
      return [stamp.slice(8,10)+"/"+stamp.slice(5,7)+" "+stamp.slice(11,16),t.label,ranking[0].name,
        out.rejection.toFixed(5),out.cutoff.toFixed(5),[out.display+(ok?" ✓":" ✕"),ok?"good":"bad"]];
    });
    const p=document.createElement("p");
    p.textContent=key+" · "+(outside?"Từ chối đúng":"Đúng tên sau ngưỡng")+" "+hits+"/"+rows.length+(outside?"":" · Top-1 "+top+"/"+rows.length);
    target.append(p);
    grid(id,["Lượt","Nhãn thật","Top-1","Điểm xét","Ngưỡng","Kết luận"],rows);
  }catch(e){message(id,e.message,true)}
}
el("knownRun").onclick=()=>showGroup("knownTable","known");
el("outsideWho").onchange=()=>el("outsideTable").replaceChildren();
el("outsideRun").onclick=()=>showGroup("outsideTable","outside");
el("run").onclick=()=>showGroup("table","trials");
el("test").onclick=()=>{
  try{const z=verify(data);message("status","Đạt · "+z.n+"/3600 điểm, "+z.count+"/360 kết luận khớp Python trên 15 cấu hình. Đây là kiểm tra phần mềm.");}
  catch(e){message("status",e.message,true)}
};
el("files").onchange=()=>el("result").replaceChildren();
el("choice").onchange=()=>["knownTable","outsideTable","table","result"].forEach(id=>el(id).replaceChildren());
