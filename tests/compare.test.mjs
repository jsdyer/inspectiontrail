import test from 'node:test';
import assert from 'node:assert/strict';
import {comparison,delay} from '../web/compare.mjs';
test('different dates, same-day statuses and missing counts stay distinct',()=>{
 const a=comparison(['2024-02-28','2024-03-01','2024-03-01'].map(date=>({date,critical:null,other:0})),'SU');
 assert.match(a[1],/2 calendar days/);
 assert.match(a[2],/critical unreported · other 0/);
 assert.equal(a.filter(s=>s.startsWith('Latest')).length,2);
 assert.deepEqual(comparison([{date:'2025-02-29'}],'SU'),[]);
 assert.equal(delay({offence:'2024-01-02',published:'2023-01-01'}),'');
 assert.match(delay({offence:'2024-01-02',published:'2024-01-03'}),/1 calendar day after/);
});
test('only explicit compliance counts',()=>{
 const a=comparison([{date:'2 Mar, 2026',findings:[{status:'DEFICIENT'},{status:'COMPLIED DURING INSPECTION'}]}],'NS');
 assert.match(a[2],/2 listed findings · 1 marked/);
 assert.match(a[1],/no second date/);
});
