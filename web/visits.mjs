// A filter stays inside one disclosed history. Keep the original row order,
// spelling, repeated dates and missing entries, and never change the download.
const fold = value => String(value ?? '').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
const yearOf = date => String(date).match(/^(\d{4})-\d\d-\d\d$/)?.[1] || String(date).match(/, (\d{4})$/)?.[1] || '';

export function matchingVisits(rows, {query='', year='', category='', matched=false}) {
  const words = [...new Set(fold(query).split(/\s+/).filter(Boolean))];
  const visible = rows.filter(row => {
    if ((matched && !row.matched) || (year && yearOf(row.date)!==year)
      || (category && row.category!==category)) return false;
    const text = fold(row.text);
    return words.every(word => text.includes(word));
  });
  return {words, visible};
}

// Map matches in folded words back to the original source spelling. Do not use
// a regular expression built from the visitor's text.
export function highlightRanges(text, words) {
  const indices = [];
  let lower = '', offset = 0;
  for (const char of text) {
    const part = fold(char);
    for(let i=0; i<part.length; i++) indices.push(offset);
    lower += part;
    offset += char.length;
  }
  indices.push(offset);
  const ranges = [];
  for (const word of words) {
    if (!word.length) continue;
    let start = 0;
    while ((start = lower.indexOf(word, start)) !== -1) {
      ranges.push([indices[start], indices[start + word.length]]);
      start += word.length;
    }
  }
  const result = [];
  for (const [start, end] of ranges.sort((a,b) => a[0]-b[0])) {
    const prior = result.at(-1);
    if (prior && prior[1] >= start) prior[1] = Math.max(end, prior[1]);
    else result.push([start, end]);
  }
  return result;
}

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if(text) node.textContent = text;
  if(cls) node.className = cls;
  return node;
}
function label(text, input) {
  const title = el('label',text);
  title.append(input);
  return title;
}
function button(text, action, cls='quiet') {
  const node = el('button',text,cls);
  node.type = 'button';
  node.onclick = action;
  return node;
}
function highlight({fields}, words) {
  for (const {node, text} of fields) {
    const ranges = words.length ? highlightRanges(text, words) : [];
    if(!ranges.length && !node.firstElementChild) continue;
    node.replaceChildren();
    let offset = 0;
    for (const [start, end] of ranges) {
      node.append(text.slice(offset,start), el('mark',text.slice(start,end)));
      offset = end;
    }
    node.append(text.slice(offset));
  }
}

export function visitReader(timeline, entries, {category, matches}={}) {
  timeline.className = 'dated-entries';
  const rows = entries.map((entry, i) => {
    const section = timeline.children[i];
    section.tabIndex = -1;
    const fields = [...section.querySelectorAll('h3,p,strong,li')]
      .filter(node => !node.childElementCount && !node.classList.contains('visit-hit'))
      .map(node => ({node,text:node.textContent}));
    return {section, fields, date:entry.date, category:entry.type || entry.status,
      text:fields.map(field=>field.text).join(' '), matched:matches?.includes(entry)};
  });
  if(rows.length<2) return;
  const tools = el('div', '', 'visit-tools');
  tools.setAttribute('role','group');
  tools.setAttribute('aria-label','Explore this history');
  const summary = el('strong');
  summary.setAttribute('role','status');
  const query = el('input');
  query.type = 'search';
  query.maxLength = 100;
  query.autocomplete = 'off';
  query.placeholder = 'Words in this history';
  const year = el('select'), type = el('select'), matched = el('input');
  matched.type = 'checkbox';
  const filter = el('div','','visit-filter');
  filter.append(label('Search dated entries',query));
  year.add(new Option('All years',''));
  for(const y of [...new Set(rows.map(row=>yearOf(row.date)).filter(Boolean))].sort().reverse())
    year.add(new Option(y,y));
  if(year.options.length>2) filter.append(label('Year', year));
  type.add(new Option(category==='Status'?'All statuses':'All types',''));
  for(const item of new Set(rows.map(row=>row.category).filter(Boolean))) type.add(new Option(item,item));
  if(category && type.options.length>2) filter.append(label(category, type));
  const picker = el('select');
  const jump = el('div','','visit-jump');
  function go(node) {
    node.focus({preventScroll:true});
    node.scrollIntoView({block:'start'});
  }
  jump.append(label('Jump to a date',picker),button('Go',()=>go(rows[Number(picker.value)].section),'visit-go'));
  const reset = button('Clear filters',()=>{
    query.value = year.value = type.value = '';
    matched.checked = false;
    update();
    query.focus({preventScroll:true});
  },'visit-clear');
  const counts = el('div','','visit-count');
  counts.append(summary, reset);
  tools.append(filter);
  if (matches && matches.length<rows.length) {
    const limit = el('label','','visit-limit');
    limit.append(matched,'Only entries matching your Surrey search');
    tools.append(limit);
  }
  tools.append(counts,jump);
  timeline.before(tools);
  rows.forEach(row => row.section.append(button('Back to dates ↑',()=>go(query),'visit-return')));
  function update(){
    const {words,visible} = matchingVisits(rows,{query:query.value,year:year.value,category:type.value,matched:matched.checked});
    const selected = new Set(visible);
    const dates = new Set(visible.map(row=>row.date));
    const n = visible.length;
    summary.textContent = n ? n+' of '+rows.length+' entries · '+dates.size+(dates.size===1?' date':' dates')
      : 'No entries match. Clear filters to see all dates.';
    reset.hidden = !(query.value || year.value || type.value || matched.checked);
    jump.hidden = n===0;
    picker.replaceChildren();
    for(const [i,row] of rows.entries()){
      row.section.hidden = !selected.has(row);
      highlight(row,row.section.hidden ? [] : words);
      if(!row.section.hidden) {
        const text = [row.date,row.category].filter(Boolean).join(' · ');
        picker.add(new Option(text+' · #'+(i+1),i));
      }
    }
  }
  query.oninput = year.onchange = type.onchange = matched.onchange = update;
  update();
}
