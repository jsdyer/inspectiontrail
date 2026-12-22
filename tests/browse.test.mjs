import test from 'node:test';
import assert from 'node:assert/strict';
import {ordered,suggestions} from '../web/browse.mjs';

test('sort complete matches, using only the matching Surrey visits, with missing dates last',()=>{
  const a={row:{name:'Z',visits:[{date:'2026-02-08'}]},matches:[{date:'2024-12-10'}]};
  const b={row:{name:'A'},matches:[]};
  const c={row:{name:'É'},matches:[{date:'2023-02-01'},{date:'2025-01-10'}]};
  const original=[a,b,c];
  assert.deepEqual(ordered(original,'date'),[c,a,b]);
  assert.deepEqual(ordered(original,'name'),[b,c,a]);
  assert.deepEqual(original,[a,b,c]);
  const first={judgment:'2020-01-01',published:'2024-12-30'};
  const second={judgment:'2024-01-01',published:'2024-11-30'};
  assert.deepEqual(ordered([first,second],'date'),[second,first]);
});
test('local suggestions respect names, accents, operators and the configured maximum',()=>{
  const rows=[{name:'Café'},{name:'Café'},{operator:'Cafe Doré'},...Array.from({length:20},(_,n)=>({name:'Cafe '+n}))];
  assert.deepEqual(suggestions(rows,'ca',2),['Café','Cafe Doré']);
  assert.equal(suggestions(rows,'Cafe',16).length,16);
  assert.deepEqual(suggestions(rows,'a',5),[]);
});
