import {comparison} from './compare.mjs';
export const fold=value=>String(value??'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
export function matchesToronto(rows,query){return rows.filter(r=>(!query.id||r.id===query.id)&&fold(r.name).includes(fold(query.q||''))&&fold(r.address).includes(fold(query.address||'')));}

// Toronto supplies observation IDs, but no visit ID. Count distinct dates only.
export function repeatedFindings(groups) {
  const byText = new Map();
  for (const group of groups) {
    for (const row of group.observations) {
      const key = (row.typeDesc || '').trim().replace(/\s+/g, ' ').toLowerCase();
      if (!key || /^no (infractions?|violations?)\b/.test(key)) continue;
      if (!byText.has(key)) byText.set(key, {text:row.typeDesc, dates:new Set(), rows:new Set()});
      const item = byText.get(key);
      item.dates.add(group.date);
      item.rows.add(row);
    }
  }
  return [...byText.values()].filter(item=>item.dates.size >= 2)
    .sort((a,b)=>b.dates.size - a.dates.size);
}

export function buildingLookup(address) {
  const street = address.replace(/\s+[a-z]\d[a-z]\s*\d[a-z]\d$/i,'').trim();
  if (!/^\d+\s+\S/.test(street)) return null;
  return {street, url:'/buildingreport/?'+new URLSearchParams({city:'toronto', q:street})+'#lookup'};
}

export function observationNotes(row) {
  return [
    row.sourceName && 'Listed name: '+row.sourceName,
    row.sourceAddress && 'Listed address: '+row.sourceAddress,
    row.severity && 'Published severity: '+row.severity,
    row.OutcomeDesc ? 'Outcome: '+row.OutcomeDesc : 'No enforcement outcome supplied in this row.',
    row.OutcomeDate && 'Outcome date: '+row.OutcomeDate,
    row.amountFined && 'Published fine amount: '+row.amountFined
  ].filter(Boolean);
}

export function torontoText(report,meta) {
  const findings = repeatedFindings(report.groups);
  return [report.name,report.address,'Establishment '+report.id,
    'City of Toronto · Open Government Licence – Toronto','https://open.toronto.ca/dataset/dinesafe/',
    'Toronto DineSafe · source updated '+meta.source_updated,'Retrieved '+meta.checked_at,
    'Historical published findings; not a present-day safety determination.',
    ...comparison(report.groups,'TO'),
    ...(findings.length ? ['Repeated details on distinct dates. The operator may have changed. The wording alone cannot show whether an issue continued or was resolved.',
      ...findings.map(item=>item.text+' · '+[...item.dates].join(', '))] : []),
    ...report.groups.flatMap(g=>['\n'+g.date+' · '+g.status,...g.observations.map(o=>[
      o.observation,o.typeDesc,o.deficiencyDesc,...observationNotes(o),o.unique_id && 'Source row: '+o.unique_id
    ].filter(Boolean).join('\n'))])].join('\n');
}
