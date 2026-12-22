// Sort only within a single publisher's matches. Missing names and dates go last.
const collator=new Intl.Collator('en-CA',{numeric:true,sensitivity:'base'});
export function byDate(entry){
  if(entry.matches)return entry.matches.reduce((date,v)=>date>v.date?date:v.date,'');
  return entry.latest_date||entry.judgment||'';
}
export function ordered(rows,key){
  if(!['name','address','date'].includes(key))return rows;
  const values=rows.map(item=>{
    const row=item.row||item;
    const value=key==='date'?byDate(item):key==='address'?row.address:row.name||row.operator;
    return {item,value};
  });
  return values.sort((a,b)=>{
    if(!a.value||!b.value)return Boolean(b.value)-Boolean(a.value);
    return (key==='date'?-1:1)*collator.compare(a.value,b.value);
  }).map(r=>r.item);
}
export const fold=text=>String(text||'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().trim();
export function suggestions(rows,term,limit){
  const part=fold(term),options=new Set();
  if(part.length<2)return [];
  for(const row of rows){
    for(const text of [row.name,row.operator]){
      if(text&&fold(text).includes(part))options.add(text);
      if(options.size>=limit)return [...options];
    }
  }
  return [...options];
}
