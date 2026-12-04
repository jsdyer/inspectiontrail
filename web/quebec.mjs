// MAPAQ publishes a combined location string. Match community and street there
// without trying to split French street names from municipal names.
function fold(text) {
  return text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

export function matchesQuebec(rows, query) {
  const name = fold(query.q || '');
  const location = fold([query.address, query.town].join(' ')).split(' ').filter(Boolean);
  return rows.filter(row => {
    const address = fold(row.address);
    return (!name || [row.name, row.operator].some(value => fold(value).includes(name))) &&
      location.every(word => address.includes(word));
  });
}
