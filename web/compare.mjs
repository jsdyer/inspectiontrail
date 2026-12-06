// Work in UTC calendar days. Keep every row for a date, including conflicting statuses.
function day(value) {
  const m=/^(\d{1,2}) ([A-Za-z]{3}), (\d{4})$/.exec(value);
  if(m) value=m[3]+'-'+String('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ').indexOf(m[2])+1).padStart(2,'0')+'-'+m[1].padStart(2,'0');
  if(!/^\d{4}-\d\d-\d\d$/.test(value)) return null;
  const ms=Date.parse(value+'T00:00:00Z');
  return Number.isFinite(ms)&&new Date(ms).toISOString().slice(0,10)===value?ms/86400000:null;
}
export function delay(row){
  const start=day(row.offence), end=day(row.published);
  return start===null||end===null||end<start?'':`Published ${end-start} calendar ${end-start===1?'day':'days'} after the offence. Check the operator on the offence date.`;
}
const count=(n,word)=>n+' '+word+(n===1?'':'s');
export function comparison(rows,area){
  const days=new Map();
  for(const r of rows){
    const key=day(r.date);
    if(key===null)return [];
    if(!days.has(key))days.set(key,[]);
    days.get(key).push(r);
  }
  const dates=[...days.keys()].sort((a,b)=>b-a);
  if(!dates.length)return [];
  const describe=r=>{
    if(area==='TO'){
      const graded=r.observations.filter(o=>/^(M|S|C) - /.test(o.severity||'')).length;
      return r.status+' · '+count(graded,'graded observation');
    }
    if(area==='SU')return (r.type||'Type unspecified')+' · critical '+(r.critical??'unreported')+' · other '+(r.other??'unreported');
    const fixed=r.findings.filter(f=>f.status==='COMPLIED DURING INSPECTION').length;
    return count(r.findings.length,'listed finding')+(fixed?' · '+fixed+' marked complied during inspection':'');
  };
  return ['What changed between the latest dates?',
    count(dates.length,'distinct date')+' in this history. '+(dates.length>1?
      count(dates[0]-dates[1],'calendar day')+' between the latest two.':'There is no second date here to compare.'),
    ...dates.slice(0,2).flatMap((d,i)=>days.get(d).map(r=>(i?'Previous':'Latest')+' · '+r.date+' · '+describe(r))),
    'These entries can cover different issues or operators. Read the original wording below before assuming a finding was resolved.'];
}
