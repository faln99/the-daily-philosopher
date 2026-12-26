(() => {
  const { api, el, formatDate } = window.TDP;
  const root = document.getElementById('bookmark-results');
  const count = document.getElementById('bookmark-count');
  async function load() {
    try {
      const data = await api('/api/bookmarks');
      root.replaceChildren();
      count.textContent = `${(data.items || []).length} pemikiran tersimpan`;
      if (!(data.items || []).length) {
        root.append(el('div','empty-state','Belum ada pemikiran yang disimpan. Gunakan tombol “Simpan” pada penemuan harian atau arsip.'));
        return;
      }
      data.items.forEach(item => {
        const card = el('article','archive-card');
        const meta = el('div','card-meta');
        meta.append(el('span','',formatDate(item.publication_date)));
        meta.append(el('span','tag',item.verification_status === 'verified' ? 'TERVERIFIKASI' : 'SEBAGIAN'));
        card.append(meta);
        card.append(el('h3','',item.philosopher?.name || 'Filsuf'));
        card.append(el('p','card-tradition',`${item.philosopher?.historical_period || ''} · ${item.philosopher?.philosophical_tradition || ''}`));
        card.append(el('p','card-thought',item.translated_text || ''));
        const foot = el('div','card-foot');
        const open = el('a','text-link','Buka entri →'); open.href = `/?date=${encodeURIComponent(item.publication_date)}`;
        const remove = el('button','quiet-button','Hapus dari tersimpan'); remove.type='button';
        remove.addEventListener('click',async()=>{
          remove.disabled=true;
          try { await api(`/api/bookmarks/${item.id}/toggle`,{method:'POST',body:'{}'}); card.remove(); const left=root.querySelectorAll('.archive-card').length; count.textContent=`${left} pemikiran tersimpan`; if(!left) root.append(el('div','empty-state','Belum ada pemikiran yang disimpan.')); }
          catch(error){remove.textContent=error.message;remove.disabled=false;}
        });
        foot.append(open,remove); card.append(foot); root.append(card);
      });
    } catch(error) { root.replaceChildren(el('div','empty-state',error.message)); }
  }
  load();
})();
