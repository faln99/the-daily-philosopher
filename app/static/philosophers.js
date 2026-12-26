(() => {
  const { api, el, formatDate } = window.TDP;
  const $ = id => document.getElementById(id);
  let philosophers = [];

  function render(items) {
    const root = $('philosopher-groups'); root.replaceChildren();
    if (!items.length) { root.append(el('div','empty-state','Tidak ada filsuf yang cocok dengan pencarian.')); return; }
    const groups = new Map();
    items.forEach(p => { const name = p.category || 'Tradisi lainnya'; if (!groups.has(name)) groups.set(name, []); groups.get(name).push(p); });
    groups.forEach((group, name) => {
      const section = el('section','philosopher-group'); section.append(el('h2','',name));
      const list = el('div','philosopher-list');
      group.forEach(p => {
        const button = el('button','philosopher-card'); button.type = 'button';
        button.append(el('strong','',p.name)); button.append(el('span','',`${p.historical_period} · ${p.philosophical_tradition}`));
        button.addEventListener('click', () => showDetail(p.slug));
        list.append(button);
      });
      section.append(list); root.append(section);
    });
  }

  async function showDetail(slug) {
    const panel = $('philosopher-detail'); panel.classList.remove('hidden'); panel.replaceChildren(el('div','state-message','Memuat profil…'));
    try {
      const p = await api(`/api/philosophers/${encodeURIComponent(slug)}`); panel.replaceChildren();
      const close = el('button','detail-close','×'); close.type='button'; close.setAttribute('aria-label','Tutup'); close.addEventListener('click',()=>panel.classList.add('hidden')); panel.append(close);
      panel.append(el('div','eyebrow','PROFIL FILSUF'));
      panel.append(el('h2','',p.name));
      panel.append(el('div','muted',`${p.historical_period} · ${p.philosophical_tradition}`));
      panel.append(el('p','',p.biography));
      panel.append(el('h3','','Karya utama'));
      const works = el('ul','detail-works'); (p.major_works || []).forEach(w=>works.append(el('li','',w))); panel.append(works);
      panel.append(el('h3','','Referensi tepercaya'));
      if (!(p.references || []).length) panel.append(el('p','muted','Belum ada referensi yang tercatat. Referensi akan ditambahkan setelah proses riset yang menggunakan sumber terkait berhasil.'));
      (p.references || []).forEach(reference => {
        const row = el('div','detail-entry');
        const link = el('a','text-link',reference.title || reference.domain || 'Buka sumber');
        link.href = window.TDP.safeUrl(reference.url); link.target='_blank'; link.rel='noopener noreferrer'; row.append(link);
        row.append(el('div','source-kind',reference.is_primary ? 'SUMBER PRIMER' : 'SUMBER AKADEMIS / PENDUKUNG'));
        panel.append(row);
      });
      panel.append(el('h3','','Penemuan filosofis terkait'));
      if (!(p.entries || []).length) panel.append(el('p','muted','Belum ada pemikiran harian yang diterbitkan untuk filsuf ini.'));
      (p.entries || []).forEach(entry => {
        const block = el('div','detail-entry');
        block.append(el('div','section-kicker',formatDate(entry.publication_date)));
        block.append(el('p','',entry.translated_text));
        const a = el('a','text-link','Lihat entri →'); a.href = `/?date=${encodeURIComponent(entry.publication_date)}`; block.append(a);
        panel.append(block);
      });
    } catch (error) { panel.replaceChildren(el('p','',error.message)); }
  }

  async function init() {
    try {
      const data = await api('/api/philosophers'); philosophers = data.items || []; render(philosophers);
      const requestedSlug = decodeURIComponent(location.hash.replace(/^#/, ''));
      if (requestedSlug) {
        const match = philosophers.find(item => item.slug === requestedSlug);
        if (match) showDetail(match.slug);
      }
    } catch (error) { $('philosopher-groups').replaceChildren(el('div','empty-state',error.message)); }
  }
  $('philosopher-search').addEventListener('input', () => {
    const q = $('philosopher-search').value.toLowerCase().trim();
    render(philosophers.filter(p => [p.name,p.biography,p.philosophical_tradition,p.historical_period].join(' ').toLowerCase().includes(q)));
  });
  init();
})();
