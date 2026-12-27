// Catalog filtering stays in the browser. Only fixed profile links select a byline on arrival.
(() => {
  const field = document.getElementById('study-filter');
  const scope = document.getElementById('study-scope');
  const topic = document.getElementById('study-topic');
  const author = document.getElementById('study-author');
  const year = document.getElementById('study-year');
  const clear = document.getElementById('study-clear');
  const status = document.getElementById('study-count');
  const normalize = value => value.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const rows = Array.from(document.querySelectorAll('#study-list tr'), row => ({
    row,
    group: row.hasAttribute('data-archive') ? 'archive' : 'current',
    authors: (row.dataset.authors || 'other').split(' '),
    label: normalize([row.dataset.topic, row.dataset.keywords || '', ...Array.from(row.cells, cell => cell.textContent)].join(' '))
  }));
  if (![field, scope, clear, status, topic, author, year].every(Boolean) || !rows.length) return;
  const values = key => [...new Set(rows.map(({row}) => row.dataset[key]).filter(Boolean))].sort();
  for (const label of values('topic')) topic.add(new Option(label, label));
  for (const date of values('year').reverse()) year.add(new Option(date, date));

  function filterStudies() {
    const words = normalize(field.value).split(' ');
    let count = 0;
    for (const {row, group, label, authors} of rows) {
      const matches = (scope.value === 'all' || scope.value === group) &&
        (!topic.value || topic.value === row.dataset.topic) &&
        (!year.value || year.value === row.dataset.year) &&
        (!author.value || authors.includes(author.value));
      row.hidden = !matches || !words.every(word => label.includes(word));
      if (!row.hidden) count++;
    }
    status.textContent = count ? count + ' of ' + rows.length : 'No matches. Clear filters or try another title.';
  }
  function reset() {
    field.value = topic.value = author.value = year.value = '';
    scope.value = 'all';
  }
  function fromProfile() {
    if (['#author-division', '#author-norman', '#author-bark'].includes(location.hash)) {
      reset();
      // Older links used the executive director's name; briefs now carry the division's.
      author.value = location.hash === '#author-norman' ? 'division' : location.hash.slice(8);
      document.getElementById('latest').scrollIntoView();
    }
    filterStudies();
  }
  field.parentElement.hidden = false;
  field.addEventListener('input', filterStudies);
  for (const select of [scope, topic, author, year]) select.addEventListener('change', filterStudies);
  clear.addEventListener('click', () => {
    reset();
    filterStudies();
    field.focus();
  });
  window.addEventListener('hashchange', fromProfile);
  window.addEventListener('pageshow', event => event.persisted ? filterStudies() : fromProfile());
})();
