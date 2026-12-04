import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import {inspectionParseSearch,inspectionParseReport} from '../web/source.mjs';import {parameters,loadWatchlist,storeWatchlist,advisoryLabel,reportText} from '../web/model.mjs';
const search=fs.readFileSync(new URL('./fixtures/search.html',import.meta.url),'utf8'),report=fs.readFileSync(new URL('./fixtures/report.html',import.meta.url),'utf8');
test('complete official search preserves all23 source establishments, not presets',()=>{const data=inspectionParseSearch(search);assert.equal(data.total,23);assert.equal(data.establishments.length,23);assert.equal(data.source_updated,'24 Nov, 2026 3:12 AM');assert.throws(()=>inspectionParseSearch(search.replace('>23<','>24<')));});
test('advisory removal dates and historical deficiencies coexist without an active warning inference',()=>{const data=inspectionParseReport(report,'3820280');assert.equal(data.advisories[0].removed,'Nov 18, 2026');assert.equal(data.inspections[0].date,'24 Sep, 2026');assert.equal(data.inspections[0].findings.length,2);assert.equal(data.inspections[0].findings[0].status,'DEFICIENT');assert.match(data.inspections[0].findings[0].remedy,/Post Boil Water Advisory/);assert.match(advisoryLabel(data.advisories[0]),/Removed/);assert.match(reportText(data,'source-date','check-date'),/source-date/);assert.ok(!('score' in data));});
test('unknown source response fails closed instead of yielding fake empty data',()=>{assert.throws(()=>inspectionParseSearch('<html>Unknown Error</html>'));assert.throws(()=>inspectionParseReport('<html>Unknown Error</html>','123'));});
test('arbitrary names and towns round trip through encoded parameters',()=>{const p=parameters({q:'A New Café & Co',town:'New Town',mode:'search'},'123');assert.equal(p.get('q'),'A New Café & Co');assert.equal(p.get('id'),'123');});
test('watchlist survives explicit save/reload and handles disabled storage',()=>{let v=null;const storage={getItem:()=>v,setItem:(k,value)=>v=value};const list=[{id:'123',name:'New Cafe',address:'Somewhere',query:{q:'New Cafe'}}];assert.ok(storeWatchlist(storage,list));assert.deepEqual(loadWatchlist(storage),list);assert.deepEqual(loadWatchlist(null),[]);assert.equal(storeWatchlist(null,list),false);v='{}';assert.deepEqual(loadWatchlist(storage),[]);});
test('two provincial listings can share one report without losing either address',()=>{
  const row=address=>'<tr class="ResultsTableRow1"><td><a href="Details.aspx?Id1=123">Food truck</a></td><td class="ResultsTableAddress">'+address+'</td></tr>';
  const html='<span id="lblLastUploadDateTime">3 Dec, 2026</span><span id="LblResultsCount">2</span>'+row('Amherst')+row('Dieppe');
  const data=inspectionParseSearch(html);
  assert.equal(data.total,2);
  assert.deepEqual(data.establishments.map(r=>[r.address,r.shared_report]),[['Amherst',true],['Dieppe',true]]);
  assert.throws(()=>inspectionParseSearch(html.replace('>2</span>','>3</span>')),/Incomplete/);
});
