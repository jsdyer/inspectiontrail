for (const form of document.querySelectorAll('.g-search:not(.ns-lookup)')) form.hidden = false;

// Filter the already published guide list, without retaining the query.
const finder = document.querySelector('.g-finder');
if (finder) {
  const input = document.querySelector('#g-filter');
  const status = document.querySelector('#g-status');
  const items = [...document.querySelectorAll('.g-lists li')];
  const groups = document.querySelectorAll('.g-lists section');
  const normalize = text => text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '');
  const update = () => {
    const words = normalize(input.value.trim()).split(/\s+/);
    let count = 0;
    for (const item of items) {
      const title = normalize(item.textContent);
      item.hidden = !words.every(word => title.includes(word));
      if (!item.hidden) count++;
    }
    for (const group of groups) group.hidden = !group.querySelector('li:not([hidden])');
    status.textContent = count
      ? count + ' of ' + items.length + ' guides. Each guide lists its sources, dates and coverage.'
      : 'No matching guide. Try a shorter street name or choose Search reports above.';
  };
  finder.hidden = false;
  input.addEventListener('input', update);
  document.querySelector('#g-clear').addEventListener('click', () => {
    input.value = '';
    update();
    input.focus();
  });
  window.addEventListener('pageshow', update);
  update();
}
