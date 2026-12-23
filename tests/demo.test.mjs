import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {search} from '../web/search.mjs';
const {passages,runs}=JSON.parse(readFileSync('web/demo.json'));
test('every displayed quote is an exact code-point slice',()=>{
  for(const {sources,answer} of runs){
    assert.equal(answer,sources[0].quote);
    for(const s of sources){
      const p=passages.find(p=>p.id===s.passage_id);
      assert.equal([...p.text].slice(s.start,s.end).join(''),s.quote);
    }
  }
});
test('unknown terms abstain and headings are excluded',()=>{
  assert.equal(search('الفضاء',passages),null);
  assert.equal(search('الشمس',[{text:'ما هي الشمس؟'}]),null);
});
test('Unicode offsets survive emoji and vocalization',()=>{
  const text='🌿.  تُسقَى النباتات صباحًا.';
  const r=search('النباتات',[{text}]);
  assert.equal(r.quote,'تُسقَى النباتات صباحًا.');
  assert.equal([...text].slice(r.start,r.end).join(''),r.quote);
});
