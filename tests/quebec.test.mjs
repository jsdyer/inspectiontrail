import test from 'node:test';
import assert from 'node:assert/strict';
import {matchesQuebec} from '../web/quebec.mjs';

test('Québec filters combine operator or trading name with accented locations',()=>{
  const rows=[{name:'Café du coin',operator:'123 Québec',address:'12 rue de l’Église, Montréal'}];
  assert.deepEqual(matchesQuebec(rows,{q:'cafe',town:'Montreal',address:"l'eglise"}),rows);
  assert.deepEqual(matchesQuebec(rows,{q:'123 quebec'}),rows);
  assert.deepEqual(matchesQuebec(rows,{q:'cafe',town:'Laval'}),[]);
});
