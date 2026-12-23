const stop=new Set('ما من عن في كان هو هل لا على متى كيف لماذا الى التي ما هي كم'.split(' '));
function tokens(text){
  const words=text.normalize('NFKD').replace(/[\p{M}ـ]/gu,'').replace(/ى/g,'ي').toLowerCase().match(/[\p{L}\p{N}]+/gu)??[];
  return words.filter(t=>!stop.has(t)).map(t=>t.replace(/^ال(?=.{3})/u,''));
}
export function search(question,passages){
  const q=[...new Set(tokens(question))];
  if(!q.length) return null;
  const rows=[];
  for(const p of passages){
    let pos=0;
    for(const match of p.text.matchAll(/[^.!?؟\n]+[.!?؟]*/gu)){
      const quote=match[0].trim();
      if(!quote||/[?؟]$/u.test(quote)) continue;
      const offset=p.text.indexOf(quote,pos);
      pos=offset+quote.length;
      const start=Array.from(p.text.slice(0,offset)).length;
      rows.push({quote,start,end:start+Array.from(quote).length,passage_id:p.id,terms:tokens(quote)});
    }
  }
  const avg=rows.reduce((s,r)=>s+r.terms.length,0)/rows.length||1;
  for(const row of rows) row.score=0;
  for(const token of q) {
    const df=rows.filter(r=>r.terms.includes(token)).length;
    const idf=Math.log(1+(rows.length-df+.5)/(df+.5));
    for(const row of rows) {
      const tf=row.terms.filter(t=>t===token).length;
      row.score+=idf*tf*2.2/(tf+1.2*(.25+.75*row.terms.length/avg));
    }
  }
  return rows.sort((a,b)=>b.score-a.score).find(r=>r.score>0)??null;
}
