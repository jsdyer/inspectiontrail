import {visitReader} from './visits.mjs';
import {fold, ordered, suggestions} from './browse.mjs';
import {comparison,delay} from './compare.mjs';
function compare(box,rows,area){
  const [heading,...lines]=comparison(rows,area);
  if(!heading)return;
  const panel=el('section',undefined,'comparison');
  panel.append(el('h4',heading),...lines.map(line=>el('p',line)));
  box.append(panel);
}
import {searchRows,visitLines,reportText as surreyText} from './surrey.mjs';
import {matchesQuebec} from './quebec.mjs';
import {matchesToronto,torontoText,repeatedFindings,buildingLookup,observationNotes} from './toronto.mjs';
import {parameters,loadWatchlist,storeWatchlist,advisoryLabel,reportText} from './model.mjs';
const $=id=>document.getElementById(id),el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const storage=(()=>{try{return localStorage}catch{return null}})();
let quebecCapture,surreyCapture;
let torontoIndex,torontoIndexPromise;const torontoChunks=new Map();
let watch=loadWatchlist(storage),generation=0,config,snapshot;
const regionButtons=document.querySelectorAll('[data-region]');
const form=$('search'), selectArea=$('jurisdiction');
function refreshMode(){
  const list=selectArea.value==='NS'&&$('mode').value!=='search';
  for(const id of ['query','address','town'])$(id).disabled=list||(id==='town'&&selectArea.value==='TO');
  form.classList.toggle('report-listing',list);
}
$('mode').onchange=refreshMode;
for(const button of regionButtons)button.onclick=()=>{
  if(selectArea.value===button.dataset.region && !form.dataset.watching)return;
  selectArea.value=button.dataset.region;
  selectArea.dispatchEvent(new Event('change'));
};
$('reset-form').onclick=()=>{
  selectArea.dispatchEvent(new Event('change'));
  $('query').focus();
};
$('query').oninput=()=>{
  const local={TO:torontoIndex?.records,SU:surreyCapture?.records,QC:quebecCapture?.rows};
  const rows=local[selectArea.value];
  if(!rows)return;
  $('names').replaceChildren(...suggestions(rows,$('query').value,config.suggestion_limit||10).map(name=>new Option(name,name)));
};
function resetTools(title='Results'){
  delete form.dataset.watching;
  $('result-title').textContent=title;
  for(const id of ['result-tools','order-label','watch-filter','rerun','copy-search','share-fallback'])$(id).hidden=true;
  $('ordering').onchange=null;
}
function shareResults(url){
  const copy=$('copy-search'),fallback=$('share-fallback');
  $('result-tools').hidden=copy.hidden=false;
  copy.textContent='Copy search link';
  copy.title='Includes the submitted search terms';
  fallback.hidden=true;
  fallback.href=url.href;
  copy.onclick=async()=>{
    const address=fallback.href;
    try{
      await navigator.clipboard.writeText(address);
      if(fallback.href===address)copy.textContent='Copied ✓';
    }catch{
      fallback.hidden=false;
      fallback.focus();
    }
  };
}
function requestedOrder(params){
  const value=params.get('order');
  return ['date','name','address'].includes(value)?value:'';
}
function orderPicker(area,matches,url,renderPage){
  const select=$('ordering');
  const options=[['Source order',''],['Name A–Z','name'],['Street address','address'],
    [area==='QC'?'Newest judgment':area==='SU'?'Latest matching visit':'Latest inspection','date']];
  select.replaceChildren(...options.map(([label,value])=>new Option(label,value)));
  const initial=new URL(url,location.href).searchParams.get('order');
  if(options.some(([,value])=>value===initial))select.value=initial;
  $('order-label').hidden=matches.length<2;
  const target=new URL(url,location.href);
  const paint=()=>{
    if(select.value)target.searchParams.set('order',select.value);
    else target.searchParams.delete('order');
    shareResults(target);
    $('results').replaceChildren();
    renderPage(ordered(matches,select.value),target);
  };
  select.onchange=paint;
  paint();
}
$('watch-term').oninput=()=>{
  const part=fold($('watch-term').value);
  let shown=0;
  for(const item of $('results').children){
    item.hidden=!fold(item.textContent).includes(part);
    if(!item.hidden)shown++;
  }
  $('status').textContent=shown+' of '+watch.length+' watched establishments';
};

function watchCount() {
  $('watch-count').hidden = !watch.length;
  $('watch-count').textContent = watch.length.toLocaleString('en-CA');
}
watchCount();
function displayTimestamp(value) {
  // Keep the publisher’s date, precision and offset accessible without parsing local time.
  const match = /^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})(?::\d{2}(?:\.\d+)?)?(Z|[+-]\d{2}:\d{2})?$/.exec(value);
  if (!match) return String(value);
  const stamp = el('time', match[1] + ' ' + match[2] +
    (match[3] ? (['Z','+00:00'].includes(match[3]) ? ' UTC' : ' ' + match[3]) : ''));
  stamp.dateTime = value;
  stamp.title = value;
  return stamp;
}
function focusResults() {
  $('status').focus({preventScroll:true});
  $('status').scrollIntoView({block:'start'});
}
function persist(){watchCount();$('storage-status').textContent=storeWatchlist(storage,watch)?'Watchlist saved on this device. Re-run a search to check for updates.':'Browser storage is unavailable. Your list will last only while this tab is open.';}
function fields(){return {jurisdiction:$('jurisdiction').value,q:$('query').value.trim(),town:$('town').value.trim(),address:$('address').value.trim(),mode:$('mode').value,...($('jurisdiction').value==='SU'?{visit:$('su-visit').value,year:$('su-year').value.trim(),finding:$('su-finding').value.trim()}:{})};}
function setFields(q){
  if(q.visit && ![...$('su-visit').options].some(o=>o.value===q.visit))$('su-visit').add(new Option(q.visit,q.visit));
  for(const k of ['visit','year','finding'])$('su-'+k).value=q[k]||'';
  $('jurisdiction').value=q.jurisdiction||'NS';setJurisdiction();for(const [id,k] of [['query','q'],['town','town'],['address','address'],['mode','mode']])$(id).value=q[k]||(k==='mode'?'search':'');refreshMode();}
async function api(kind,query,id){
  let response, body;
  try {
    response=await fetch(config.api_base+'/api/inspectiontrail/'+kind+'?'+parameters(query,id),{signal:AbortSignal.timeout(40000)});
    body=await response.json();
  } catch {
    throw new Error('The live lookup did not return a readable response. Please try again.');
  }
  if(!response.ok){
    const message=body?.error?.message;
    throw new Error(message && !message.includes('while this adapter') ? message :
      'Inspection Trail could not load the provincial records. Try again or check the provincial website directly.');
  }
  if(!body?.data || !body.fetched_at || (kind==='search' && !Array.isArray(body.data.establishments)))
    throw new Error('The provincial lookup returned an unexpected response.');
  return body;
}
function describeSearch(q) {
  if(q.mode && q.mode!=='search') return [...$('mode').options].find(o=>o.value===q.mode)?.textContent || q.mode;
  return [q.q && 'Name “'+q.q+'”', q.town && 'Community “'+q.town+'”', q.address && 'Street “'+q.address+'”'].filter(Boolean).join(' · ');
}
function tuckAwayResults() {
  const box=$('results');
  if(!box.firstElementChild) return;
  let previous=box.querySelector('#previous-results');
  if(!previous){
    previous=el('details');
    previous.id='previous-results';
    previous.append(el('summary','Show previous results'+(box.dataset.label?' · '+box.dataset.label:'')), ...box.childNodes);
    box.append(previous);
  }
  previous.open=false;
}
function officialLookup(){
  const a=link('Open Nova Scotia’s official search ↗',config.official_search);
  a.target='_blank';
  a.rel='noopener noreferrer';
  return a;
}
function retiredWarnings(){
  generation++;
  $('submit').disabled=false;
  tuckAwayResults();
  resetAddress();
  const past=el('button','Search warnings from the past 12 months');
  past.type='button';
  past.onclick=()=>{setFields({mode:'warnings-year'});$('search').requestSubmit();};
  $('status').replaceChildren(el('strong','Current warnings unavailable'),
    el('p','Nova Scotia no longer offers this search. The past-year list includes historical warnings and cannot establish which ones remain active.'),
    past,el('p'));
  $('status').lastChild.append(officialLookup());
}
function searchFailure(q,error){
  const retry=el('button','Retry this search');
  retry.type='button';
  retry.onclick=()=>{setFields(q);$('search').requestSubmit();};
  const notice=el('div',undefined,'lookup-error');
  const actions=el('div',undefined,'actions');
  actions.append(retry,officialLookup());
  notice.append(el('strong','Live search incomplete'),el('p',error.message),
    el('p','To repeat the lookup on the provincial site, use these details.'),el('p',describeSearch(q)),actions);
  if($('previous-results')) notice.append(el('p','You can reopen the previous results below. They belong to an earlier lookup.'));
  $('status').replaceChildren(notice);
}
function link(label, href) {
  const a = el('a', label);
  a.href = href;
  return a;
}
function resetAddress() {
  history.replaceState(null, '', location.pathname + location.hash);
}
function sameListing(a,b){
  return a.id===b.id && (String(a.id).startsWith('TO:') || String(a.id).startsWith('SU:') || (a.name===b.name && a.address===b.address));
}
function reportView(report,sourceDate,checkedAt,row){const box=el('div',undefined,'report');
  if(row.name!==report.name || row.address!==report.address)
    box.append(el('p','The name or address on the official report differs from this listing. Check the report details before attributing any findings to this location.','notice'));
  box.append(el('h3','Inspection history'),el('strong',report.name),el('p',report.address),el('p','Source edition: '+sourceDate+' · Retrieved '+checkedAt,'small'));
  const source = el('p', 'Find ' + report.name + ' at ' + report.address + ' in ');
  source.append(link('Nova Scotia’s official search', config.official_search), '. Compare inspection dates with the provincial report.');
  box.append(source);
  compare(box,report.inspections,'NS');
  if(report.advisories.length){box.append(el('h3','Boil-water advisory history'));for(const a of report.advisories)box.append(el('p',advisoryLabel(a),'timeline'));}else box.append(el('p','No boil-water advisory rows published in this report.','small'));
  const timeline=el('div');
  const saved=snapshot.captures.some(c=>c.reports?.[report.id]===report);
  const dates=new Map();
  for(const item of report.inspections){
    const section=el('section',undefined,'timeline');
    section.dataset.inspectionDate=item.date;
    section.append(el('h3','Inspected '+item.date));
    if(item.annotation)section.append(el('p',item.annotation));
    section.append(el('p',item.summary));
    for(const finding of item.findings){
      const block=el('div',undefined,'finding');
      block.append(el('strong',finding.status+' · at this inspection'),el('p',finding.finding),
        el('strong','Required remedy'),el('p',finding.remedy));
      section.append(block);
    }
    // Only saved provincial examples support a direct link to a visit.
    if(saved){
      const entry=dates.get(item.date)||0;
      const params=new URLSearchParams({jurisdiction:'NS',capture:report.id,visit:item.date,entry});
      section.append(link('Link to this dated entry','?'+params));
      dates.set(item.date,entry+1);
    }
    timeline.append(section);
  }
  const download=el('button','Download this dated report','quiet');download.addEventListener('click',()=>{const blob=new Blob([reportText(report,sourceDate,checkedAt)],{type:'text/plain;charset=utf-8'}),url=URL.createObjectURL(blob),a=el('a');a.href=url;a.download='inspectiontrail-'+report.id+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  box.append(download,timeline);
  visitReader(timeline,report.inspections);
  return box;
}
function render(data,query,checkedAt,kind,reports={}){
  resetTools(kind.startsWith('Saved example')?'Saved example':'Results');
  if(kind.startsWith('Saved example')){
    $('result-tools').hidden=$('rerun').hidden=false;
    $('rerun').onclick=()=>{setFields(query);$('search').requestSubmit($('submit'));};
    $('rerun').textContent='Check live · '+query.label;
    $('rerun').title='Send this example search through CoolCode to Nova Scotia';
  }
  $('results').dataset.label=kind+' · '+describeSearch(query)+' · Retrieved '+checkedAt;
  $('results').replaceChildren();
  const count=data.truncated ? 'Showing the first '+data.establishments.length+' of '+data.total+' listings. Narrow your search to see other matches.' :
    data.total+(data.total===1?' listing':' listings');
  $('status').replaceChildren(el('strong',kind+' · '+count),' · ',
    'Province’s upload: '+data.source_updated+' · Retrieved: ', displayTimestamp(checkedAt));
  if(!data.establishments.length)$('results').append(el('p','No establishments matched this search. Try a shorter name, a community or the official source.','notice'));
  const buttons=[];
  const saveLabel=row=>watch.some(w=>sameListing(w,row))?'Remove from watchlist':'Watch establishment';
  for(const row of data.establishments){
    const card=el('article',undefined,'card'),actions=el('div',undefined,'actions'),open=el('button','Read inspection history'),save=el('button',saveLabel(row),'quiet'),area=el('div');
    open.setAttribute('aria-expanded','false');
    card.append(el('span','NOVA SCOTIA · '+kind,'eyebrow'),el('h2',row.name),el('p',row.address));
    if(row.shared_report)card.append(el('p','Several provincial listings link to report '+row.id+'. Check the name and address on the report. Your watchlist saves this listing separately.','notice'));
    actions.append(open,save);card.append(actions,area);$('results').append(card);
    buttons.push([row,save]);
    save.addEventListener('click',()=>{
      const existing=watch.some(w=>sameListing(w,row));
      watch=existing?watch.filter(w=>!sameListing(w,row)):[...watch,{...row,query:{...query}}];
      for(const [item,button] of buttons)button.textContent=saveLabel(item);
      persist();
    });
    open.addEventListener('click',async()=>{if(open.getAttribute('aria-expanded')==='true'){area.hidden=true;open.setAttribute('aria-expanded','false');open.textContent='Read inspection history';return;}area.hidden=false;open.setAttribute('aria-expanded','true');open.textContent='Hide inspection history';if(area.childNodes.length&&!area.dataset.failed)return;area.dataset.failed='';open.disabled=true;area.replaceChildren(el('p','Reading the dated inspection report…','small'));
      try{let report=reports[row.id],date=data.source_updated,retrieved=checkedAt;if(!report){const body=await api('report',query,row.id);report=body.data.report;date=body.data.source_updated;retrieved=body.fetched_at;}area.replaceChildren(reportView(report,date,retrieved,row));}catch(error){
        const message=el('div',undefined,'lookup-error');
        message.setAttribute('role','status');
        message.append(el('p',error.message),el('p','Search the provincial site for '+row.name+' at '+row.address+'.'),officialLookup());
        area.replaceChildren(message);
        area.dataset.failed='true';
        open.setAttribute('aria-expanded','false');
        open.textContent='Retry inspection history';
      }finally{open.disabled=false;}});
  }
}
function starter(c, fillForm=true) {
  generation++;
  $('submit').disabled=false;
  resetAddress();
  if(!c){
    resetTools();
    $('results').replaceChildren();
    $('status').textContent='Saved examples are unavailable. You can still run a live Nova Scotia search or choose another area.';
    return;
  }
  if (fillForm) setFields(c.query);
  render(c,c.query,snapshot.checked_at,'Saved example · '+c.query.label,c.reports);
}
$('search').addEventListener('submit', async event => {
  event.preventDefault();
  if(event.submitter === $('submit')) focusResults();
  const q = fields();
  resetTools();
  if(q.jurisdiction==='NS' && q.mode!=='search') q.q=q.town=q.address='';

  if (q.jurisdiction === 'SU') return searchSurrey(q);
  if (q.jurisdiction === 'QC') return searchQuebec(q);
  if (q.jurisdiction === 'TO') return searchToronto(q);
  tuckAwayResults();
  if (q.mode === 'search' && Math.max(q.q.length, q.town.length, q.address.length) < 2) {
    $('status').textContent = 'Enter at least two characters of a name, community or street.';
    return;
  }
  const token = ++generation;
  $('submit').disabled = true;
  $('status').textContent = 'Searching the official provincial reports…';
  try {
    const result = await api('search', q);
    if (token !== generation) return;
    render(result.data, q, result.fetched_at, 'Live search');
    // Offer a reproducible link without adding a private search to browser history.
    const url = new URL(location.pathname, location.origin);
    url.search = parameters(q);
    url.searchParams.set('jurisdiction', 'NS');
    url.searchParams.set('lookup', '1');
    const prior = new URLSearchParams(location.search);
    if (prior.has('lookup') && !prior.has('capture') &&
        ['mode','q','town','address'].every(k => (prior.get(k) || (k === 'mode' ? 'search' : '')) === q[k])) {
      history.replaceState(null, '', url.search + location.hash);
    } else if (location.search) resetAddress();
    shareResults(url);
    $('status').append(' · ', link('Link to repeat this live search', url),
      ' (includes the search terms and may return newer reports)');
  } catch (error) {
    if (token === generation) searchFailure(q,error);
  } finally {
    if (token === generation) $('submit').disabled = false;
  }
});
function showSaved(){
  resetTools('My watchlist');
  form.dataset.watching='true';
  $('watch-term').value='';
  if(watch.length>1)$('result-tools').hidden=$('watch-filter').hidden=false;
  generation++;
  $('submit').disabled=false;
  resetAddress();
  $('results').dataset.label='My watchlist';
  $('results').replaceChildren();
  $('status').textContent=watch.length+(watch.length===1?' watched establishment':' watched establishments');
  for(const item of watch){
    const toronto=String(item.id).startsWith('TO:'),surrey=String(item.id).startsWith('SU:');
    const card=el('article',undefined,'card'),actions=el('div',undefined,'actions');
    const button=el('button',surrey?'Find this Surrey history':toronto?'Find this Toronto establishment':'Run saved search');
    const remove=el('button','Remove from watchlist','quiet');
    actions.append(button,remove);
    if(item.shared_report)actions.append(el('span','This listing shares provincial report '+item.id+' with other results.','small'));
    card.append(el('span',surrey?'SURREY':toronto?'TORONTO':'NOVA SCOTIA','eyebrow'),el('h2',item.name),el('p',item.address),actions);
    button.onclick=()=>{
      if(surrey){const query={jurisdiction:'SU',id:item.id.slice(3)};setFields(query);searchSurrey(query);}
      else if(toronto){
        // The establishment ID survives name changes and distinguishes chain locations.
        const query={jurisdiction:'TO',id:item.id.slice(3)};
        setFields(query);
        searchToronto(query);
      }else{
        if(item.query.mode==='current-warnings')return retiredWarnings();
        setFields(item.query);
        $('search').requestSubmit();
      }
    };
    remove.onclick=()=>{
      watch=watch.filter(w=>!sameListing(w,item));
      persist();
      showSaved();
    };
    $('results').append(card);
  }
  if(!watch.length)$('results').append(el('p','Choose “Watch establishment” on a search result to save it here.'));
}
$('show-saved').addEventListener('click',()=>{ showSaved(); focusResults(); });
$('clear-saved').addEventListener('click',()=>{watch=[];persist();$('show-saved').click();});
function openCaptured(params, query) {
  const id = params.get('capture');
  const capture = snapshot.captures.find(item => Object.hasOwn(item.reports, id));
  if (!capture) {
    setFields(query);
    if(!snapshot.captures.length){
      $('status').textContent='The saved examples could not load. Retry this link or search the provincial registry.';
      return;
    }
    $('status').textContent = 'This example is outside the current capture. Run the search to look up its latest provincial report.';
    return;
  }
  const report = capture.reports[id];
  setFields(capture.query);
  render({...capture, total: 1, truncated: false, establishments: [report]}, capture.query,
         snapshot.checked_at, 'Selected captured history', capture.reports);
  const card = $('results').querySelector('.card');
  card.querySelector('button[aria-expanded]').click();
  const visit = params.get('visit');
  const matching = [...card.querySelectorAll('[data-inspection-date]')].filter(section => section.dataset.inspectionDate === visit);
  const target = matching[Number(params.get('entry') || 0)] || card.querySelector('.report');
  if (visit && !matching.length) {
    $('status').append(' The linked date is outside the current capture.');
  }
  target.tabIndex = -1;
  target.focus({preventScroll: true});
  target.scrollIntoView({block: 'start'});
}

$('jurisdiction').addEventListener('change',()=>{
  const jurisdiction=$('jurisdiction').value;
  resetTools();
  setFields({jurisdiction});
  $('results').replaceChildren();
  resetAddress();
  if(jurisdiction==='SU') searchSurrey(fields());
  else if(jurisdiction==='QC') searchQuebec(fields());
  else if(jurisdiction==='TO') searchToronto(fields());
  else starter(snapshot.captures[0],false);
});

// Keep the search controls from submitting against a half-loaded configuration.
$('submit').disabled = $('jurisdiction').disabled = $('show-saved').disabled = true;
try {
  [config, snapshot] = await Promise.all([
    fetch('./config.json').then(r => r.json()),
    fetch('./data/latest.json',{signal:AbortSignal.timeout(10000)})
      .then(r=>r.ok?r.json():null)
      .then(data=>Array.isArray(data?.captures)?data:{captures:[]})
      .catch(()=>({captures:[]}))
  ]);
  $('submit').disabled = $('jurisdiction').disabled = $('show-saved').disabled = false;
  selectArea.parentElement.hidden=true;
  $('region-picker').hidden=false;
  setJurisdiction();
  for (const capture of snapshot.captures) {
    const button = el('button', capture.query.label, 'quiet');
    button.addEventListener('click', () => { starter(capture); focusResults(); });
    $('starters').append(button);
  }
  const params = new URL(location.href).searchParams;
  if(params.get('jurisdiction')==='SU'){
    const q={jurisdiction:'SU',order:requestedOrder(params)};
    for(const k of ['id','q','town','address','visit','year','finding'])q[k]=(params.get(k)||'').slice(0,120);
    setFields(q);await searchSurrey(q);
    if($('jurisdiction').value==='SU' && (q.id||q.address||q.visit||q.finding||q.q||q.year)){
      $('status').tabIndex=-1;$('status').focus({preventScroll:true});$('status').scrollIntoView();
    }
  } else if (params.get('jurisdiction') === 'QC') {
    setFields({jurisdiction:'QC',q:(params.get('q')||'').slice(0,120),
      town:(params.get('town')||'').slice(0,100),address:(params.get('address')||'').slice(0,120)});
    await searchQuebec({...fields(),order:requestedOrder(params)});
    if(selectArea.value==='QC' && (fields().q||fields().address||fields().town))focusResults();
  } else if (params.get('jurisdiction') === 'TO') {
    const q = {jurisdiction: 'TO', order:requestedOrder(params), q: params.get('q') || '', address: params.get('address') || '', id: params.get('id') || ''};
    setFields(q);
    if(q.id) {
      const key=params.has('row')?'row':'compare';
      if(params.get(key))q[key]=params.get(key).slice(0,120);
    }
    await searchToronto(q);
    if(selectArea.value==='TO' && !q.id && (q.address||q.q))focusResults();
  } else if (params.get('jurisdiction') === 'NS' && (params.has('capture') || params.get('lookup') === '1')) {
    const query = {jurisdiction: 'NS', mode: 'search', q: (params.get('q') || '').slice(0,120),
                   town: (params.get('town') || '').slice(0,100), address: (params.get('address') || '').slice(0,120)};
    const mode = params.get('mode');
    if (!params.has('capture') && [...$('mode').options].some(option => option.value === mode)) query.mode = mode;
    if (mode==='current-warnings' && !params.has('capture')) retiredWarnings();
    else if (params.has('capture')) openCaptured(params, query);
    else {
      setFields(query);
      $('search').requestSubmit();
    }
  } else starter(snapshot.captures[0],false);
} catch {
  $('status').textContent = 'The starter capture could not load. Reload the page or use the official provincial search linked below.';
}

function setJurisdiction(){
  const value=$('jurisdiction').value, ns=value==='NS', qc=value==='QC', su=value==='SU';
  for(const id of ['su-help','su-visit-label','su-year-label','su-finding-label'])$(id).hidden=!su;
  for(const id of ['su-visit','su-year','su-finding'])$(id).disabled=!su;
  $('ns-help').hidden=!ns;
  form.dataset.area=value;
  for(const button of regionButtons)button.setAttribute('aria-pressed',String(button.dataset.region===value));
  $('names').replaceChildren();
  if(ns)$('query').removeAttribute('list');else $('query').setAttribute('list','names');
  $('name-label').textContent=qc?'Business or operator':su?'Name or tracking number':'Establishment name';
  refreshMode();
  $('examples').hidden=!ns||!snapshot.captures.length;
  $('search-scope').textContent=ns?'Enter two or more characters in any field or choose a report list. CoolCode sends your search to Nova Scotia.':
    su?'Search the city download on this device. Visit type, year and finding must match the same inspection.':
    qc?'Search Québec convictions on this device. Try a business, operator or town. The file excludes routine inspections.':
    'Search the Toronto DineSafe download on this device. Try a street such as Danforth, then compare findings across dates and check outcomes.';
  $('qc-help').hidden=!qc;
  $('town').disabled=value==='TO';
  $('mode').disabled=!ns;
  $('town').parentElement.hidden=value==='TO';
  $('mode').parentElement.hidden=!ns;
  $('town').placeholder=su?'Surrey':qc?'Montréal':'Halifax';
  $('address').placeholder=su?'King George':qc?'Rue or postal code':ns?'Barrington':'Danforth';
  $('query').placeholder=su?'Name or tracking number':qc?'Business or operator':'All or part of the name';
  $('submit').textContent=su?'Search Surrey records':ns?'Search official reports':qc?'Search Québec convictions':'Search Toronto capture';
}
function quebecCard(row){
  const card=el('article',undefined,'card qc-card');
  const dates=el('dl',undefined,'judgment-dates');
  for(const [name,value] of [['Offence',row.offence],['Judgment',row.judgment],['Published',row.published],['Fine',row.fine]]){
    const item=el('div');
    item.append(el('dt',name),el('dd',value || 'Not listed'));
    dates.append(item);
  }
  card.append(el('span','Québec · Food conviction','eyebrow'),
    el('h2',row.name || row.operator),el('p',row.address),dates);
  if(delay(row))card.append(el('p',delay(row),'small'));
  if(row.name) card.append(el('p','Recorded operator · '+row.operator));
  if(row.note) {
    const note=el('p',row.note);
    note.lang='fr';
    const ceased = row.note === "L'exploitant, qui opérait à la date de l'infraction, a cessé ses opérations";
    card.append(el('strong',ceased ? 'The operator at the time has since ceased operations, according to MAPAQ.' : 'Check the operator note'),note);
  }
  const details=el('details'), original=el('p',row.finding);
  original.lang='fr';
  details.append(el('summary','Read the offence in French'),original,
    el('p',[row.kind,'P-29',row.regulation,row.section && 'Art. '+row.section,row.agency].filter(Boolean).join(' · ')),
    el('p','Published '+row.published));
  card.append(details);
  return card;
}

async function searchQuebec(query){
  resetTools('Québec convictions');
  const token=++generation;
  const results=$('results'), status=$('status');
  results.replaceChildren();
  results.dataset.label='Québec food convictions';
  $('submit').disabled=true;
  status.textContent='Loading Québec convictions…';
  try{
    if(!quebecCapture){
      const response=await fetch('./data/quebec.json');
      if(!response.ok) throw Error('Capture unavailable');
      quebecCapture=await response.json();
    }
    const data=quebecCapture;
    if(token!==generation)return;
    const matches=matchesQuebec(data.rows,query);
    const url=new URL(location.href);
    url.search='?jurisdiction=QC';
    url.hash='';
    for(const k of ['q','town','address','order']) if(query[k])url.searchParams.set(k,query[k]);
    // Keep newly typed filters out of browser history until a visitor opens the share link.
    const prior=new URL(location.href);
    const unchanged=prior.searchParams.get('jurisdiction')==='QC' &&
      ['q','town','address'].every(k=>(prior.searchParams.get(k)||'')===(query[k]||''));
    if(!unchanged) history.replaceState(null,'',location.pathname+'?jurisdiction=QC');
    orderPicker('QC',matches,url,(rows,url)=>{
    const summary=el('span');
    status.replaceChildren();
    if(data.retained)status.append(el('strong','The '+data.last_attempt_at.slice(0,10)+' refresh failed. Showing the earlier download. '));
    status.append(summary,' · Published '+data.earliest_publication+' to '+data.latest_publication+
      ' · Downloaded '+data.checked_at.slice(0,10)+' UTC · ',link('Share this search (includes filters)',url.href));
    const more=el('button','Show more convictions','quiet');
    let count=0;
    function showMore(){
      more.remove();
      for(const row of rows.slice(count,count+25)) {
        results.append(quebecCard(row));
        count++;
      }
      summary.textContent=rows.length.toLocaleString()+' of '+data.record_count.toLocaleString()+' Québec conviction rows match · '+count+' shown'+($('ordering').value?'':', newest publications first');
      if(count<rows.length)results.append(more);
    }
    more.onclick=showMore;
    showMore();
    if(!rows.length)results.append(el('p','No matching conviction in this file. Try a street or part of the operator name. An absent record tells you nothing about inspection results.'));
    });
  }catch{
    if(token===generation)status.textContent='The Québec file could not load. Try again or open the official MAPAQ dataset above.';
  }finally{
    if(token===generation)$('submit').disabled=false;
  }
}
async function readToronto(){if(torontoIndex)return torontoIndex;if(!torontoIndexPromise)torontoIndexPromise=fetch('./data/toronto-index.json').then(r=>{if(!r.ok)throw Error('Toronto capture could not load.');return r.json()}).then(d=>{torontoIndex=d;return d}).catch(e=>{torontoIndexPromise=null;throw e});return torontoIndexPromise;}
async function torontoReport(row){if(!torontoChunks.has(row.chunk)){const r=await fetch('./data/toronto/'+row.chunk+'.json');if(!r.ok)throw Error('The captured Toronto timeline could not load.');torontoChunks.set(row.chunk,await r.json());}const found=torontoChunks.get(row.chunk).find(r=>r.id===row.id);if(!found)throw Error('The timeline is missing from this capture. Reload to get the latest index.');return found;}
function torontoURL(report, params={}) {
  return '?'+new URLSearchParams({jurisdiction:'TO',id:report.id,...params});
}

function repeatPanel(report, selected) {
  const items=repeatedFindings(report.groups);
  const panel=el('details',undefined,'repeat-panel');
  panel.open=!!selected;
  panel.append(el('summary','Repeated findings · '+items.length+(items.length===1?' match':' matches')),
    el('p',report.name+' · '+report.address,'small'),el('h4','Which findings appeared again?'));
  if(report.groups.some(group=>group.observations.some(row=>row.sourceName||row.sourceAddress)))
    panel.append(el('p','This ID has different names or addresses. Check the listings on each entry before comparing.','notice'));
  if (!items.length) {
    panel.append(el('p','No detailed finding appears on two different dates in this download. Only identical wording counts.'));
    return panel;
  }
  const label=el('label','Compare a finding ('+items.length+')');
  const choice=el('select');
  items.forEach((item,i)=>choice.add(new Option(item.dates.size+' dates · '+item.text,i)));
  label.append(choice);
  if(items.length>1)panel.append(label);
  const summary=el('div');
  summary.setAttribute('aria-live','polite');
  panel.append(summary);
  function draw(item) {
    const id=[...item.rows][0].unique_id;
    summary.replaceChildren(el('p',item.text,'repeat-detail'),
      el('strong','Recorded on '+item.dates.size+' different dates'),
      el('p','Same wording for this establishment ID. A later pass or a gap cannot tell us if the issue was fixed. Operators may have changed.','small'),
      link('Link to this comparison',torontoURL(report,{compare:id})));
    for (const group of report.groups) {
      const rows=group.observations.filter(row=>item.rows.has(row));
      const entry=el('div',undefined,rows.length?'repeat-date':'repeat-date small');
      entry.append(el('strong',group.date+' · '+group.status));
      if (!rows.length) entry.append(el('div','This wording was absent.'));
      for(const row of rows) {
        for(const note of observationNotes(row))entry.append(el('div',note));
        entry.append(link('See original entry for '+group.date,torontoURL(report,{row:row.unique_id})));
      }
      summary.append(entry);
    }
  }
  const index=selected ? items.findIndex(item=>[...item.rows].some(row=>row.unique_id===selected)) : 0;
  if(index<0) {
    if(items.length===1)panel.insertBefore(label,summary);
    choice.insertBefore(new Option('Choose another finding',''),choice.firstChild);
    choice.value='';
  } else {
    choice.value=String(index);
    draw(items[index]);
  }
  choice.onchange=()=>choice.value==='' ? summary.replaceChildren() : draw(items[choice.value]);
  return panel;
}

function torontoView(report,meta,query) {
  const box=el('div',undefined,'report');
  box.append(el('h3','Toronto DineSafe timeline'),el('p','Source updated '+meta.source_updated+' · Retrieved '+meta.checked_at,'small'),
    el('p','We group rows by date and status. There is no separate visit ID. Statuses describe the dates shown.'));
  const source=el('p','Establishment '+report.id+' · ');
  source.append(link('City of Toronto DineSafe data','https://open.toronto.ca/dataset/dinesafe/'),' · ',
    link('Link to this establishment',torontoURL(report)));
  box.append(source);
  const panel=repeatPanel(report,query.compare);
  box.append(panel);
  compare(box,report.groups,'TO');

  const lookup=buildingLookup(report.address);
  if(lookup){
    const next=el('p',undefined,'building-lookup');
    next.append(link('Search rental buildings at '+lookup.street+' in Building Report',lookup.url),
      el('span','Toronto apartment evaluations cover a separate program. Different premises can share an address.','small'));
    box.append(next);
  }
  const timeline=el('div');
  box.append(timeline);
  let target=query.compare && panel.querySelector('.repeat-detail') ? panel : null;
  for(const g of report.groups) {
    const section=el('section',undefined,'timeline');
    section.dataset.status=g.status;
    section.append(el('h3',g.date+' · '+g.status));
    for(const o of g.observations) {
      const block=el('div',undefined,'finding');
      if(query.row && query.row===o.unique_id) {
        block.classList.add('linked-row');
        block.append(el('strong',report.name+' · '+g.date+' · '+g.status));
        target=block;
      }
      if(o.observation)block.append(el('p',o.observation));
      if(o.typeDesc)block.append(el('p',o.typeDesc));
      if(o.deficiencyDesc)block.append(el('p','Category: '+o.deficiencyDesc));
      for(const note of observationNotes(o))block.append(el('p',note));
      block.append(link('Link to this entry',torontoURL(report,{row:o.unique_id})));
      section.append(block);
    }
    timeline.append(section);
  }
  if(query.row||query.compare) {
    if(!target) {
      target=el('p','This linked entry or comparison is unavailable in the current download. Check the full timeline below.','notice');
      box.insertBefore(target,panel);
    }
    target.tabIndex=-1;
    target.dataset.target='true';
  }
  const download=el('button','Download this dated report','quiet');
  download.onclick=()=>{
    const url=URL.createObjectURL(new Blob([torontoText(report,meta)],{type:'text/plain;charset=utf-8'})),a=el('a');
    a.href=url;a.download='inspectiontrail-toronto-'+report.id+'.txt';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  box.insertBefore(download,timeline);
  visitReader(timeline,report.groups,{category:'Status'});
  return box;
}
async function searchToronto(query){
resetTools('Toronto inspections');
const token=++generation;$('submit').disabled=true;$('status').textContent='Loading the Toronto DineSafe capture…';try{const meta=await readToronto();if(token!==generation)return;const rows=matchesToronto(meta.records,query);$('results').dataset.label='Toronto · '+describeSearch(query);$('results').replaceChildren();const u=new URL(location.href), prior=new URLSearchParams(u.search);
u.search='';u.hash='';u.searchParams.set('jurisdiction','TO');
for(const k of ['q','address','id','row','compare','order'])if(query[k])u.searchParams.set(k,query[k]);
const unchanged=prior.get('jurisdiction')==='TO'&&['q','address','id'].every(k=>(prior.get(k)||'')===(query[k]||''));
history.replaceState(null,'',query.id||unchanged?u:location.pathname+'?jurisdiction=TO');
orderPicker('TO',rows,u,(rows,u)=>{
let shown=0;const more=el('button','Show 50 more establishments','quiet');
function showMore(){more.remove();for(const row of rows.slice(shown,shown+50)){const card=el('article',undefined,'card'),actions=el('div',undefined,'actions'),open=el('button','Read inspection history'),key='TO:'+row.id,save=el('button',watch.some(w=>w.id===key)?'Remove from watchlist':'Watch establishment','quiet'),area=el('div');open.setAttribute('aria-expanded','false');card.append(el('span','TORONTO · DATED DOWNLOAD','eyebrow'),el('h2',row.name),el('p',row.address),el('p','Latest recorded: '+row.latest_date+' · '+row.latest_statuses.join(' / '),'small'));actions.append(open,save);
if(row.repeat)actions.append(link('Compare repeated findings',torontoURL(row,{compare:row.repeat})));
card.append(actions,area);$('results').append(card);
save.onclick=()=>{const existing=watch.some(w=>w.id===key);watch=existing?watch.filter(w=>w.id!==key):[...watch,{id:key,name:row.name,address:row.address,query:{jurisdiction:'TO',q:row.name,address:''}}];save.textContent=existing?'Watch establishment':'Remove from watchlist';persist();};
open.onclick=async()=>{if(open.getAttribute('aria-expanded')==='true'){area.hidden=true;open.setAttribute('aria-expanded','false');open.textContent='Read inspection history';return;}area.hidden=false;open.disabled=true;try{const report=await torontoReport(row);area.replaceChildren(torontoView(report,meta,query));
const target=area.querySelector('[data-target]');
if(target){target.focus({preventScroll:true});target.scrollIntoView({block:'start'});}
open.setAttribute('aria-expanded','true');open.textContent='Hide inspection history';}catch(e){area.replaceChildren(el('p',e.message,'notice'));}finally{open.disabled=false;}};
if(query.id && (query.row || query.compare))open.click();
}shown=Math.min(rows.length,shown+50);
  $('status').replaceChildren(el('strong','Toronto capture · '+rows.length.toLocaleString()+(rows.length===1?' match':' matches')+' · showing '+shown),el('br'),
    'Source updated ',displayTimestamp(meta.source_updated),' · Retrieved ',displayTimestamp(meta.checked_at),
    ' · ',link('Share this Toronto search',u.href),' (includes the filters)');
  if(shown<rows.length)$('results').append(more);
}
more.onclick=showMore;showMore();
if(!rows.length)$('results').append(el('p',query.id?'This establishment ID is outside the current Toronto capture. Search by name or address to check other listings.':'No match in this downloaded window. This does not establish that the establishment has no inspection history. Try another spelling or the official DineSafe search.','notice'));
});
}catch(e){if(token===generation)$('status').textContent=e.message+' The previous results below are unchanged.';}finally{if(token===generation)$('submit').disabled=false;}}

function surreyURL(q){
  const params=new URLSearchParams({jurisdiction:'SU'});
  for(const key of ['id','q','town','address','visit','year','finding','order'])if(q[key])params.set(key,q[key]);
  return '?'+params;
}

function surreyCard({row,matches},q,data){
  const key='SU:'+row.id,name=row.name||'No unique directory match';
  const card=el('article',undefined,'card su-card');
  const details=el('details'),actions=el('div',undefined,'actions');
  card.append(el('span','SURREY · '+row.id,'eyebrow'),el('h2',name),
    el('p',row.name?row.address+', '+row.town+' · directory listing':'The source supplies a tracking number without a unique name and address match.'));
  const saved=()=>watch.some(w=>w.id===key);
  const label=()=>saved()?'Remove from watchlist':'Watch establishment';
  const save=el('button',label(),'quiet');
  save.onclick=()=>{
    watch=saved()?watch.filter(w=>w.id!==key):[...watch,{id:key,name,address:row.address,query:{jurisdiction:'SU',id:row.id}}];
    save.textContent=label();persist();
  };
  actions.append(save,link('Link to this tracking number',surreyURL({id:row.id})));
  if(!row.visits.length){
    card.append(el('p','No inspection row matched this directory ID in the city download. Check Fraser Health for other records.'),actions);
    return card;
  }
  const filtered=Boolean(q.year||q.finding||q.visit);
  details.append(el('summary','Read full history · '+row.visits.length+' dated '+(row.visits.length===1?'row':'rows')+' · latest '+row.visits[0].date));
  if(filtered)card.append(el('p',matches.length+' matching '+(matches.length===1?'entry':'entries')+' in this history.'));
  const fill=()=>{
    if(details.childElementCount>1)return;
    details.append(el('p','Check the operator on the inspection date. A directory listing may be newer. A rating describes that visit only. Follow-ups can address different issues.'));
    compare(details,row.visits,'SU');
    const timeline=el('div');
    for(const v of row.visits){
      const section=el('section',undefined,'timeline');
      if(filtered && matches.includes(v))section.append(el('strong','Matches your visit filters','visit-hit'));
      const [heading,rating,counts,...findings]=visitLines(v);
      section.append(el('h3',heading),el('p',rating+' · '+counts));
      const list=el('ul');
      for(const finding of findings){
        // Keep commas inside a finding. Show unfamiliar formats verbatim.
        const parts=/^(\d+),(Not Critical|Critical),(.+),(Not Repeat|Repeat)$/.exec(finding);
        if(!parts){list.append(el('li',finding));continue;}
        const [,code,category,description,repeat]=parts;
        const line=el('li',undefined,'visit-finding');
        line.append(el('strong',code+' · '+category+' · '+repeat),el('p',description));
        list.append(line);
      }
      section.append(list,el('p','City inspection row '+v.source_row,'small'));
      timeline.append(section);
    }
    const download=el('button','Download this dated report','quiet');
    download.onclick=()=>{
      const url=URL.createObjectURL(new Blob([surreyText(row,data)],{type:'text/plain;charset=utf-8'}));
      const a=link('',url);a.download='inspectiontrail-surrey-'+row.id+'.txt';a.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
    };
    details.append(download,timeline);
    visitReader(timeline,row.visits,{category:'Inspection type',matches:filtered?matches:null});
  };
  details.ontoggle=()=>{if(details.open)fill();};
  if(q.id){fill();details.open=true;}
  card.append(actions,details);
  return card;
}

async function searchSurrey(q){
  resetTools('Surrey inspections');
  const token=++generation,results=$('results'),status=$('status');
  results.replaceChildren();results.dataset.label='Surrey · City of Surrey download';
  $('submit').disabled=true;
  status.textContent='Loading the Surrey inspection download…';
  try{
    if(!surreyCapture){
      const response=await fetch('./data/surrey.json');
      if(!response.ok)throw Error('Unavailable');
      surreyCapture=await response.json();
    }
    if(token!==generation)return;
    const data=surreyCapture;
    const types=new Set(data.records.flatMap(r=>r.visits.map(v=>v.type)));
    for(const type of types)if(![...$('su-visit').options].some(o=>o.value===type))$('su-visit').add(new Option(type,type));
    const rows=searchRows(data.records,q);
    const count=rows.reduce((n,r)=>n+r.matches.length,0);
    const url=surreyURL(q);
    const previous=new URLSearchParams(location.search);
    const unchanged=previous.get('jurisdiction')==='SU'&&['id','q','town','address','visit','year','finding'].every(k=>(previous.get(k)||'')===(q[k]||''));
    history.replaceState(null,'',unchanged?url:location.pathname+'?jurisdiction=SU');
    orderPicker('SU',rows,url,(rows,url)=>{
    const summary=el('strong');
    status.replaceChildren(summary,el('p','The newest inspection in this file is '+data.date_max+'. Records start '+data.date_min+'. The city edited the inspection layer '+data.reports_updated.slice(0,10)+' and the directory '+data.directory_updated.slice(0,10)+'. Checked '+data.checked_at.slice(0,10)+' UTC. Names may have changed.'),
      link('Edit filters','#search'),' · ',link('Share this Surrey search',url),' · ',link('Check newer Fraser Health reports',data.sources['Fraser Health reports and current lookup']));
    if(data.retained)status.prepend(el('p','Latest refresh failed. Showing the previous validated capture.','notice'));
    let shown=0;
    const more=el('button','Show 40 more tracking numbers','quiet');
    function show(){
      more.remove();
      for(const item of rows.slice(shown,shown+40))results.append(surreyCard(item,q,data));
      shown=Math.min(rows.length,shown+40);
      summary.textContent='Surrey · '+count.toLocaleString()+' matching inspection '+(count===1?'row':'rows')+' · showing '+shown+' of '+rows.length.toLocaleString()+' tracking '+(rows.length===1?'number':'numbers');
      if(shown<rows.length)results.append(more);
    }
    more.onclick=show;show();
    if(!rows.length)results.append(el('p','No match in this city download. Try a shorter name, a different street spelling or the Fraser Health lookup.','notice'));
    });
  }catch{
    if(token===generation)status.textContent='The Surrey download could not load. Retry the search or use the official Fraser Health link under Coverage.';
  }finally{if(token===generation)$('submit').disabled=false;}
}

// Keep the catalogue's update link with the data, clear of the illustrated heading.
const introNotice=document.querySelector('.streetfront .publication');
function placeNotice(){
  const stamp=introNotice.querySelector('cc-notice');
  if(stamp){
    noticeObserver.disconnect();
    document.querySelector('.shortcuts').after(stamp);
  }
}
const noticeObserver=new MutationObserver(placeNotice);
noticeObserver.observe(introNotice,{childList:true});
placeNotice();
