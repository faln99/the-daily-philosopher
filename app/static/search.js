(() => {
  const { api, el, formatDate, safeUrl } = window.TDP;
  const $ = id => document.getElementById(id);
  let timer = null;
  let controller = null;
  const groups = [
    ['entries', 'Pemikiran harian'],
    ['philosophers', 'Filsuf'],
    ['concepts', 'Konsep filosofis'],
    ['sources', 'Sumber dalam arsip']
  ];

  function internalLink(url) {
    return typeof url === 'string' && url.startsWith('/') && !url.startsWith('//') ? url : '#';
  }

  function renderGroup(root, key, title, items) {
    if (!items || !items.length) return;
    const section = el('section', 'global-search-group');
    section.append(el('h2', '', title));
    const list = el('div', 'global-search-list');
    items.forEach(item => {
      const card = el('article', 'global-search-card');
      const link = el('a', 'global-search-card-title',
        key === 'entries' ? `${item.philosopher || 'Filsuf'} · ${formatDate(item.date)}` :
        key === 'philosophers' ? item.name :
        key === 'concepts' ? item.name : (item.title || 'Sumber'));
      if (key === 'sources') {
        link.href = safeUrl(item.url); link.target = '_blank'; link.rel = 'noopener noreferrer';
      } else {
        link.href = internalLink(item.url);
      }
      card.append(link);
      const description = key === 'entries' ? item.text :
        key === 'philosophers' ? `${item.period || ''} · ${item.tradition || ''}` :
        key === 'concepts' ? `${item.domain ? item.domain + ' · ' : ''}${item.description || ''}` :
        `${item.author ? item.author + ' · ' : ''}${item.source_type || ''}`;
      if (description) card.append(el('p', '', description));
      list.append(card);
    });
    section.append(list); root.append(section);
  }

  async function search() {
    const query = $('global-search-input').value.trim();
    const status = $('global-search-status');
    const root = $('global-search-results');
    if (controller) { controller.abort(); controller = null; }
    if (query.length < 2) {
      status.textContent = 'Masukkan sedikitnya dua karakter.';
      root.replaceChildren(); return;
    }
    controller = new AbortController();
    status.textContent = 'Mencari di perpustakaan…';
    root.replaceChildren(el('div', 'state-message', 'Menelusuri arsip dan katalog…'));
    try {
      const data = await api(`/api/search?q=${encodeURIComponent(query)}`, { signal: controller.signal });
      root.replaceChildren();
      const total = groups.reduce((sum, [key]) => sum + (data[key] || []).length, 0);
      status.textContent = total ? `${total} hasil ditampilkan untuk “${query}”.` : `Belum ditemukan hasil untuk “${query}”.`;
      groups.forEach(([key, title]) => renderGroup(root, key, title, data[key] || []));
      if (!total) root.append(el('div', 'empty-state', 'Belum ada hasil yang cocok. Coba istilah lain atau telusuri Arsip secara langsung.'));
    } catch (error) {
      if (error.name === 'AbortError') return;
      status.textContent = error.message;
      root.replaceChildren();
    }
  }

  $('global-search-submit').addEventListener('click', search);
  $('global-search-input').addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(search, 280);
  });
  $('global-search-input').addEventListener('keydown', event => {
    if (event.key === 'Enter') { clearTimeout(timer); search(); }
  });
  const initial = new URLSearchParams(location.search).get('q');
  if (initial) { $('global-search-input').value = initial.slice(0, 100); search(); }
})();
