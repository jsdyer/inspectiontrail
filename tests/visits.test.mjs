import test from 'node:test';
import assert from 'node:assert/strict';
import {matchingVisits,highlightRanges} from '../web/visits.mjs';

const rows=[
  {date:'2026-01-11',category:'Follow-Up',text:'Café counter / water',matched:true},
  {date:'2026-01-11',category:'Routine',text:'Front counter'},
  {date:'7 May, 2024',text:'Faucet water'},
  {date:'Unknown',text:'(No details)'}
];

test('same-day entries keep source order, local terms must match one entry',()=>{
  const filtered=options=>matchingVisits(rows,options).visible;
  assert.deepEqual(filtered({year:'2026'}),rows.slice(0,2));
  assert.deepEqual(filtered({year:'2024'}),[rows[2]]);
  assert.deepEqual(filtered({category:'Routine',year:'2026'}),[rows[1]]);
  assert.deepEqual(filtered({matched:true}),[rows[0]]);
  assert.deepEqual(filtered({query:'front water'}),[]);
  assert.deepEqual(filtered({query:'  water  CAFE '}),[rows[0]]);
  assert.deepEqual(filtered({query:'(No'}),[rows[3]]);
  assert.deepEqual(filtered({}),rows);
});

test('text highlighting preserves accents and treats metacharacters literally',()=>{
  const text='[A] 🍽 Café, cafe\u0301';
  const original=words=>highlightRanges(text,words).map(([a,b])=>text.slice(a,b));
  assert.deepEqual(original(['cafe','afe']),['Café','cafe\u0301']);
  assert.deepEqual(original(['[a]']),['[A]']);
  assert.deepEqual(original(['.*']),[]);
});
