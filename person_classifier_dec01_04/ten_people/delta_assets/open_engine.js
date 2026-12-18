function decide(model,ranking) {
  const d1=-ranking[0].score, d2=-ranking[1].score, g=model.gate;
  const ratio=d2>0?d1/d2:1, rejection=d1*ratio**g.power;
  const decision=(ratio>=1||rejection>=g.cutoff)?"UNKNOWN":ranking[0].name;
  return {decision,display:decision==="UNKNOWN"?"Người lạ":decision,rejection,cutoff:g.cutoff};
}
function runCase(t,dev) {
  const v=trial(t.raw,t.meta);
  return ["D30", "D60", "V1M", "L3F36", "PSTD", "MSTD", "PMAD", "LOG", "FUSE", "ROB", "K_D30", "K_L3F36", "K_LOG", "K_FUSE", "K_PSTD"].map(key=>{
    const m=data.models[key+(dev?"dev":"")], ranking=classify(m,v,t.meta,t.sha);
    return {key,ranking,...decide(m,ranking)};
  });
}
function verify(data) {
  let n=0,count=0,error=0;
  for(const group of ["trials","known","outside"]) {
    for(const t of data[group]) {
      for(const out of runCase(t,group==="trials")) {
        const ref=t.expected[out.key];
        check(out.decision===ref.decision && out.display===ref.display,"Quyết định khác Python");
        count++;
        out.ranking.forEach((v,k)=>{
          check(v.name===ref.ranking[k].person,"Thứ hạng khác Python");
          error=Math.max(error,Math.abs(v.score-ref.ranking[k].score)); n++;
        });
      }
    }
  }
  check(n===3600 && count===360 && error<1e-9,"Sai số vượt ngưỡng kiểm thử");
  return {n,count,error};
}
