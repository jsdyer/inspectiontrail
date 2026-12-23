const search = document.querySelector('.ns-lookup');
search.hidden = false;
search.addEventListener('submit', event => {
  const query = search.elements.q;
  if (Math.max(...[query, search.elements.town, search.elements.address].map(field => field.value.trim().length)) < 2) {
    event.preventDefault();
    query.setCustomValidity('Enter at least two characters in the name, community or street.');
    query.reportValidity();
    query.setCustomValidity('');
  }
});

const select = document.querySelector('#datebook-establishment');
const histories = [...document.querySelectorAll('.est-history')];

function selectEntry(fragment) {
  const target = document.getElementById(fragment);
  const selected = target?.closest('.est-history') || histories[0];
  if (!selected) return;
  select.value = selected.id;
  for (const history of histories) history.hidden = history !== selected;
  const months = [...selected.querySelectorAll('.visit-group')];
  const active = months.includes(target) ? target : months[0];
  for (const month of months) month.hidden = month !== active;
  for (const link of selected.querySelectorAll('.visit-cell[href]')) {
    if (link.hash === '#' + active?.id) link.setAttribute('aria-current', 'true');
    else link.removeAttribute('aria-current');
  }
}

function navigate(fragment) {
  if (location.hash !== '#' + fragment) history.pushState(null, '', '#' + fragment);
  selectEntry(fragment);
}
if (histories.length) {
  document.querySelector('.datebook-controls').hidden = false;
  select.addEventListener('change', () => navigate(select.value));
  document.querySelector('.datebook').addEventListener('click', event => {
    const link = event.target.closest('.visit-cell[href]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    navigate(link.hash.slice(1));
    const month = document.getElementById(link.hash.slice(1));
    month.tabIndex = -1;
    month.focus();
  });
  window.addEventListener('hashchange', () => selectEntry(location.hash.slice(1)));
  window.addEventListener('popstate', () => selectEntry(location.hash.slice(1)));
  selectEntry(location.hash.slice(1));
}

// The archive works as a complete set of tables without JavaScript.
const permitType = document.querySelector('#permit-type');
const categories = document.querySelectorAll('[data-permit]');
function showCategory() {
  for (const panel of categories) panel.hidden = panel.dataset.permit !== permitType.value;
}
if (permitType) {
  showCategory();
  document.getElementById('permit-control').hidden = false;
  permitType.addEventListener('change', showCategory);
}
