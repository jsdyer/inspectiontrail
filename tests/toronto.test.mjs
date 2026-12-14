import test from 'node:test';import assert from 'node:assert/strict';
import {matchesToronto,torontoText} from '../web/toronto.mjs';
import {loadWatchlist,STORAGE_KEY} from '../web/model.mjs';
test('Toronto accepts arbitrary names, accents, streets and exact establishment links',()=>{const rows=[{id:'newABC',name:'Unlisted Café',address:'200 New Street'}];assert.equal(matchesToronto(rows,{q:'cafe',address:'new'}).length,1);assert.equal(matchesToronto(rows,{id:'wrong'}).length,0);assert.equal(matchesToronto(rows,{id:'newABC'}).length,1);});
test('watchlists preserve older NS identities and qualified Toronto identities',()=>{const values=[{id:'123',name:'NS café',query:{q:'NS'}},{id:'TO:001ABC',name:'Toronto café',query:{jurisdiction:'TO',q:'Toronto'}}];assert.deepEqual(loadWatchlist({getItem:key=>key===STORAGE_KEY?JSON.stringify(values):null}),values);});
test('dated export includes findings, outcomes and missing outcomes without implying clearance',()=>{const text=torontoText({name:'Example',address:'Address',groups:[{date:'2026-01-01',status:'Conditional Pass',observations:[{typeDesc:'A finding',OutcomeDesc:'Pending',OutcomeDate:'2026-02-01',amountFined:'123'}]}]},{source_updated:'2026-02-02',checked_at:'2026-02-03'});assert.match(text,/Conditional Pass/);assert.match(text,/A finding/);assert.match(text,/Pending/);assert.match(text,/not a present-day/);});

import {repeatedFindings,buildingLookup,observationNotes} from '../web/toronto.mjs';
test('Toronto compares only specific details across distinct dates, preserving same-day rows',()=>{
  const groups=[
    {date:'2026-01-02',status:'Pass',observations:[
      {typeDesc:' Surfaces CLEANED  improperly ',OutcomeDesc:'Pending'},
      {typeDesc:'No infractions observed'},{typeDesc:'Single date'},{observation:'Generic summary'}]},
    {date:'2026-01-02',status:'Closed',observations:[
      {typeDesc:'Surfaces cleaned improperly'},{typeDesc:'Single date'}]},
    {date:'2026-01-01',status:'Pass',observations:[
      {typeDesc:'surfaces cleaned improperly',OutcomeDesc:'Fine'},
      {typeDesc:'No infractions observed'},{typeDesc:'Surfaces cleaned properly'},{observation:'Generic summary'}]}
  ];
  const items=repeatedFindings(groups);
  assert.equal(items.length,1);
  assert.equal(items[0].dates.size,2);
  assert.equal(items[0].rows.size,3);
  assert.ok(items[0].rows.has(groups[1].observations[0]));
  const text=torontoText({id:'A',groups},{});
  assert.match(text,/2026-01-02, 2026-01-01/);
  assert.match(text,/Closed/);
  assert.match(text,/Outcome: Fine/);
});
test('Toronto preserves row-specific names, outcomes and published addresses in separate contexts',()=>{
  assert.deepEqual(observationNotes({sourceName:'Original',sourceAddress:'Other',OutcomeDate:'2026-01-01'}),[
    'Listed name: Original','Listed address: Other','No enforcement outcome supplied in this row.','Outcome date: 2026-01-01'
  ]);
  assert.equal(buildingLookup('55 CHARLES ST W M4Y 2X8').url,'/buildingreport/?city=toronto&q=55+CHARLES+ST+W#lookup');
  assert.equal(buildingLookup('No address'),null);
  assert.equal(buildingLookup('123 A & B').url,'/buildingreport/?city=toronto&q=123+A+%26+B#lookup');
});
