import {comparison} from './compare.mjs';
// Keep the source's date, rating, counts and finding wording together on each row.
const fold=value=>String(value||'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().trim();
export function searchRows(records,q){
  const out=[];
  for(const row of records){
    if(q.id && row.id!==q.id)continue;
    if(!fold(row.name+' '+row.id).includes(fold(q.q)) || !fold(row.address).includes(fold(q.address)) ||
       !fold(row.town).includes(fold(q.town)))continue;
    const matches=row.visits.filter(v=>(!q.visit||v.type===q.visit)&&(!q.year||v.date.slice(0,4)===q.year)&&
      fold(v.finding).includes(fold(q.finding)));
    if((q.visit||q.year||q.finding)&&!matches.length)continue;
    out.push({row,matches});
  }
  return out;
}

export function visitLines(v){
  return [v.date+' · '+v.type,'Published hazard rating · '+(v.rating||'Not supplied'),
    'Critical · '+v.critical+' / Non-critical · '+v.other,
    ...(v.finding?v.finding.split('|'):['No finding text supplied for this row.'])];
}

export function reportText(row,data){
  return [row.name||'No unique directory match',row.address,row.town,'Tracking number '+row.id,
    'Surrey, BC · Fraser Health inspection rows · City of Surrey open data',
    'Contains information licensed under the Open Government License – City of Surrey.',
    'Directory edited '+data.directory_updated,'Reports edited '+data.reports_updated,
    'Inspection dates in the city file '+data.date_min+' to '+data.date_max,'Retrieved '+data.checked_at,
    'Directory names and addresses may have changed. Ratings apply only to the dated visit.',
    ...comparison(row.visits,'SU'),...Object.values(data.sources),
    ...(row.visits.length?row.visits.flatMap(v=>['',...visitLines(v),'Source row '+v.source_row]):
      ['No report matched this tracking number in the city file.'])].join('\n');
}
