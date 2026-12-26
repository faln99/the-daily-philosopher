(() => {
  const { api, el, safeUrl } = window.TDP;
  const $ = id => document.getElementById(id);
  const button = $('explore-submit');
  async function submit() {
    const question = $('explore-question').value.trim();
    if (question.length < 8) { $('explore-question').focus(); return; }
    button.disabled = true; button.textContent = 'Menelusuri…';
    const output = $('explore-output'); output.replaceChildren(el('div','state-message','Mencari sumber dan menyusun jawaban…'));
    try {
      const result = await api('/api/explore',{method:'POST',body:JSON.stringify({question})});
      output.replaceChildren();
      output.append(el('div','section-kicker','HASIL PENELUSURAN'));
      const answer = el('div','explore-answer',result.answer); output.append(answer);
      const sources = el('section','explore-sources'); sources.append(el('h3','','Sumber yang ditemukan'));
      const list = el('ol');
      (result.sources || []).forEach(source => {
        const item = el('li');
        const a = el('a','',`[${source.index}] ${source.title}`); a.href = safeUrl(source.url); a.target='_blank'; a.rel='noopener noreferrer';
        item.append(a,el('span','source-kind',source.domain)); list.append(item);
      });
      sources.append(list); output.append(sources);
    } catch(error) {
      output.replaceChildren(el('div','empty-state',error.message));
    } finally { button.disabled = false; button.textContent = 'Mulai penelusuran ↗'; }
  }
  button.addEventListener('click',submit);
  $('explore-question').addEventListener('keydown',event=>{if(event.key==='Enter' && (event.ctrlKey||event.metaKey)) submit();});
})();
