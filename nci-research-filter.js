// Search the rendered catalog locally, including dates inside edition lists.
(() => {
  const field = document.getElementById('study-filter');
  const scope = document.getElementById('study-scope');
  const clear = document.getElementById('study-clear');
  const status = document.getElementById('study-count');
  const normalize = value => value.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const rows = Array.from(document.querySelectorAll('#study-list tr'), row => ({
    row,
    group: row.hasAttribute('data-archive') ? 'archive' : 'current',
    label: normalize(Array.from(row.cells, cell => cell.textContent).join(' '))
  }));
  if (!field || !scope || !clear || !status || !rows.length) return;

  function filterStudies() {
    const words = normalize(field.value).split(' ');
    let count = 0;
    for (const {row, group, label} of rows) {
      const included = scope.value === 'all' || scope.value === group;
      row.hidden = !included || !words.every(word => label.includes(word));
      if (!row.hidden) count++;
    }
    status.textContent = count ? count + ' of ' + rows.length : 'No matches. Clear filters or try another title.';
  }
  field.parentElement.hidden = false;
  field.addEventListener('input', filterStudies);
  scope.addEventListener('change', filterStudies);
  clear.addEventListener('click', () => {
    field.value = '';
    scope.value = 'all';
    filterStudies();
    field.focus();
  });
  window.addEventListener('pageshow', filterStudies);
  filterStudies();
})();
