import test from 'node:test';
import assert from 'node:assert/strict';
import {searchRows,visitLines,reportText} from '../web/surrey.mjs';
import {loadWatchlist} from '../web/model.mjs';
const row={name:'Café',id:'ABC-123',town:'Surrey',address:'1 Example St',visits:[
  {date:'2024-05-06',type:'Routine',finding:'Temperature|Cleaning',critical:0,other:2,rating:null,source_row:1},
  {date:'2025-06-02',type:'Follow-Up',finding:null,critical:0,other:0,rating:'Low',source_row:2}
]};
test('all visit conditions apply to the same row and preserve the full timeline',()=>{
  assert.equal(searchRows([row],{visit:'Follow-Up',finding:'temperature'}).length,0);
  const [result]=searchRows([row],{q:'cafe',year:'2024',address:'example',finding:'TEMP'});
  assert.equal(result.matches.length,1);
  assert.equal(result.row.visits.length,2);
  assert.equal(searchRows([row],{id:'ABC-12'}).length,0);
  assert.equal(searchRows([{...row,visits:[]}],{q:'ABC-123'}).length,1);
  assert.equal(searchRows([{...row,visits:[]}],{year:'2024'}).length,0);
});
test('missing rating and finding text stay distinct from zero counts, saves retain tracking IDs',()=>{
  assert.match(visitLines(row.visits[0]).join(' '),/Not supplied.*Critical · 0/);
  assert.match(visitLines(row.visits[1]).join(' '),/No finding text supplied/);
  const text=reportText(row,{sources:{city:'https://example.org/city'}});
  assert.ok(text.includes('Temperature\nCleaning')&&text.includes('Follow-Up')&&text.includes('https://example.org/city'));
  assert.equal(loadWatchlist({getItem:()=>JSON.stringify([{id:'SU:ABC-123',name:'Example',query:{}}])}).length,1);
});
