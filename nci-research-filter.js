// The complete list stays available without JavaScript. No search data leaves the page.
(() => {
  const field = document.getElementById('study-filter');
  const status = document.getElementById('study-count');
  const rows = Array.from(document.querySelectorAll('#study-list tr'));
  if (!field || !status || !rows.length) return;
  function filterStudies() {
    const words = field.value.trim().toLowerCase().split(/\s+/);
    let count = 0;
    for (const row of rows) {
      const label = [row.cells[1], row.cells[2]].map(cell => cell.textContent).join(' ').toLowerCase();
      row.hidden = !words.every(word => label.includes(word));
      if (!row.hidden) count++;
    }
    status.textContent = count ? count + ' of ' + rows.length : 'No matches. Try another title or category.';
  }
  field.parentElement.hidden = false;
  field.addEventListener('input', filterStudies);
  window.addEventListener('pageshow', filterStudies);
  filterStudies();
})();
