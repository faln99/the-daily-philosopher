(() => {
  const { api, el, formatDate } = window.TDP;
  const $ = id => document.getElementById(id);
  let allItems = [];
  let currentPage = 1;
  let hasMore = false;

  function makeCard(item) {
    const article = el('article', 'archive-card');
    const meta = el('div', 'card-meta');
    meta.append(el('span', '', formatDate(item.publication_date)));
    const verificationLabels = {
      verified: 'TERVERIFIKASI',
      partially_verified: 'TERVERIFIKASI SEBAGIAN',
      unverified: 'BELUM TERVERIFIKASI'
    };
    const status = el('span', 'tag', verificationLabels[item.verification_status] || 'STATUS VERIFIKASI LAIN');
    meta.append(status);
    if (window.TDP.viewerIsAdmin) {
      const editorialLabels = {
        pending_human_review: 'MENUNGGU TINJAUAN',
        approved: 'EDITORIAL DISETUJUI',
        needs_revision: 'MEMERLUKAN REVISI',
        rejected: 'DITOLAK EDITORIAL'
      };
      const reviewStatus = item.editorial_review_status || 'pending_human_review';
      const editorial = el('span', `tag editorial-${reviewStatus}`, editorialLabels[reviewStatus] || reviewStatus.toUpperCase());
      meta.append(editorial);
    }
    article.append(meta);
    const p = item.philosopher || {};
    article.append(el('h3', '', p.name || 'Filsuf'));
    article.append(el('p', 'card-tradition', `${p.historical_period || ''} · ${p.philosophical_tradition || ''}`));
    article.append(el('p', 'card-thought', item.translated_text || item.original_text || ''));
    const foot = el('div', 'card-foot');
    foot.append(el('span', 'tag', item.content_type === 'direct_quote' ? 'KUTIPAN LANGSUNG' : 'PARAFRASA'));
    const actions = el('div');
    const open = el('a', 'text-link', 'Buka entri →'); open.href = `/?date=${encodeURIComponent(item.publication_date)}`;
    const save = el('button', 'quiet-button', item.bookmarked ? '♥' : '♡'); save.type = 'button'; save.title = item.bookmarked ? 'Hapus bookmark' : 'Simpan bookmark';
    save.addEventListener('click', async (event) => {
      event.preventDefault();
      try { const result = await api(`/api/bookmarks/${item.id}/toggle`, { method: 'POST', body: '{}' }); item.bookmarked = result.bookmarked; save.textContent = result.bookmarked ? '♥' : '♡'; }
      catch (error) { save.title = error.message; }
    });
    actions.append(open, save); foot.append(actions); article.append(foot);
    return article;
  }

  async function loadFilters() {
    const data = await api('/api/philosophers');
    const pSelect = $('archive-philosopher');
    const periods = new Set();
    const traditions = new Set();
    (data.items || []).forEach(p => {
      const option = el('option', '', p.name); option.value = p.id; pSelect.append(option);
      if (p.historical_period) periods.add(p.historical_period);
      if (p.philosophical_tradition) traditions.add(p.philosophical_tradition);
    });
    [...periods].sort().forEach(period => { const o = el('option', '', period); o.value = period; $('archive-period').append(o); });
    [...traditions].sort().forEach(tradition => { const o = el('option', '', tradition); o.value = tradition; $('archive-tradition').append(o); });
  }

  async function load(append = false) {
    if (!append) { currentPage = 1; $('archive-results').replaceChildren(el('div', 'state-message', 'Memuat arsip…')); }
    const params = new URLSearchParams();
    const fields = [['q','archive-search'],['philosopher','archive-philosopher'],['period','archive-period'],['tradition','archive-tradition'],['type','archive-type'],['from','archive-from'],['to','archive-to'],['verification_status','archive-verification-status'],['editorial_status','archive-editorial-status']];
    fields.forEach(([key,id]) => { const node = $(id); if (!node) return; const value = node.value.trim(); if (value) params.set(key,value); });
    params.set('page', String(append ? currentPage + 1 : 1)); params.set('per_page','50');
    try {
      const data = await api(`/api/archive?${params.toString()}`);
      window.TDP.viewerIsAdmin = !!data.viewer_is_admin;
      const items = data.items || [];
      allItems = append ? allItems.concat(items) : items;
      currentPage = data.page || currentPage; hasMore = !!data.has_more;
      $('archive-count').textContent = `${data.count} penemuan ditemukan`;
      const container = $('archive-results'); if (!append) container.replaceChildren();
      if (!allItems.length) { container.append(el('div','empty-state','Belum ada entri yang sesuai dengan filter ini.')); $('archive-pagination').classList.add('hidden'); return; }
      items.forEach(item => container.append(makeCard(item)));
      $('archive-pagination').classList.toggle('hidden', !hasMore);
    } catch (error) {
      $('archive-count').textContent = 'Arsip tidak dapat dimuat';
      $('archive-results').replaceChildren(el('div','empty-state',error.message)); $('archive-pagination').classList.add('hidden');
    }
  }
  loadFilters().then(load).catch(error => { $('archive-results').replaceChildren(el('div','empty-state',error.message)); });
  $('archive-filter').addEventListener('click', () => load(false));
  $('archive-search').addEventListener('keydown', event => { if (event.key === 'Enter') load(false); });
  const editorialFilter = $('archive-editorial-status');
  if (editorialFilter) editorialFilter.addEventListener('change', () => load(false));
  const verificationFilter = $('archive-verification-status');
  if (verificationFilter) verificationFilter.addEventListener('change', () => load(false));
  $('archive-load-more').addEventListener('click', () => load(true));
})();
