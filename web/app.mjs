import {search} from './search.mjs';
const $=id=>document.getElementById(id);
function start({passages,runs}){
  function answer() {
    $('answer').hidden=true;
    const text=$('source').value, q=$('q').value.trim();
    const custom=text.trim().length>0;
    const docs=custom?[{id:'local',title:'نصك المحلي',text}]:passages;
    const run=!custom && runs.find(r=>r.question===q);
    const hit=run ? run.sources[0] : search(q,docs);
    if(!hit){$('mode').textContent='لم نجد اقتباسًا مطابقًا.';return;}
    const doc=docs.find(p=>p.id===hit.passage_id), chars=Array.from(doc.text);
    if(chars.slice(hit.start,hit.end).join('')!==hit.quote){
      $('mode').textContent='تعذر التحقق من الاقتباس.'; return;
    }
    $('mode').textContent=run?'نتيجة محفوظة · نموذج إسناد':'بحث محلي بالكلمات · BM25';
    $('quote').textContent=hit.quote;
    $('title').textContent=doc.title;
    $('span').textContent=doc.id+' ['+hit.start+', '+hit.end+')';
    const mark=document.createElement('mark');
    mark.textContent=hit.quote;
    $('context').replaceChildren(chars.slice(0,hit.start).join(''),mark,chars.slice(hit.end).join(''));
    $('answer').hidden=false;
  }
  for(const run of runs){
    const b=document.createElement('button');
    b.textContent=run.question;
    b.onclick=()=>{
      if($('source').value.trim()){
        $('mode').textContent='امسح النص المحلي أولًا لعرض الأمثلة.';
        $('custom').open=true; return;
      }
      $('q').value=run.question; answer();
    };
    $('examples').append(b);
  }
  for(const id of ['q','source']) $(id).oninput=()=>{
    $('answer').hidden=true; $('mode').textContent='';
  };
  $('go').disabled=false;
  $('go').onclick=answer;
  $('q').onkeydown=e=>{if(e.key==='Enter') answer()};
  $('examples').firstChild.click();
}
fetch('demo.json').then(r=>r.json()).then(start).catch(()=>$('mode').textContent='تعذّر تحميل الأمثلة.');
