(() => {
  const $ = (id) => document.getElementById(id);
  const { api, el, safeUrl } = window.TDP;
  let overview = { relationships: [], timeline: [], philosophers: [], concepts: [], entries: [] };
  let comparisons = [];
  let explorations = [];
  let collections = [];
  const relationLabels = {
    influence: 'Pengaruh terdokumentasi', disagreement: 'Pertentangan atau kritik',
    parallel: 'Kemiripan tanpa klaim pengaruh', development: 'Pengembangan atau tanggapan',
    critique: 'Kritik atau sanggahan', shared_context: 'Konteks historis bersama'
  };
  const typeLabels = {
    daily_entry: 'Filsafat harian', concept: 'Konsep', philosopher: 'Filsuf',
    comparison: 'Studi perbandingan', text_exploration: 'Eksplorasi karya asli'
  };

  function alertMessage(message, kind = '') {
    const target = $('library-alert');
    target.hidden = false;
    target.className = `library-alert ${kind}`.trim();
    target.textContent = message;
    target.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
  function clearAlert() {
    const target = $('library-alert');
    target.hidden = true;
    target.textContent = '';
  }
  function setBusy(button, busy, label) {
    if (!button) return;
    if (busy) {
      button.dataset.previousLabel = button.textContent;
      button.disabled = true;
      button.textContent = label || 'Memproses…';
    } else {
      button.disabled = false;
      button.textContent = button.dataset.previousLabel || button.textContent;
    }
  }
  function appendText(parent, tag, text, className = '') {
    const node = el(tag, className, text || '');
    parent.append(node);
    return node;
  }
  function externalLink(url, title, className = '') {
    const link = el('a', className, title || 'Buka sumber');
    link.href = safeUrl(url);
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    return link;
  }
  function showEmpty(target, title, note) {
    target.replaceChildren();
    const box = el('div', 'library-empty');
    appendText(box, 'span', '—');
    appendText(box, 'h3', title);
    appendText(box, 'p', note);
    target.append(box);
  }
  function formatYear(value) {
    if (value === null || value === undefined || value === '') return 'Tanggal belum ditentukan';
    const n = Number(value);
    return n < 0 ? `${Math.abs(n)} SM` : `${n} M`;
  }
  function formatEventDate(event) {
    if (event.date_label) return event.date_label;
    if (event.year_start !== null && event.year_start !== undefined) {
      const start = formatYear(event.year_start);
      if (event.year_end !== null && event.year_end !== undefined && event.year_end !== event.year_start) {
        return `${start} – ${formatYear(event.year_end)}`;
      }
      return start;
    }
    return 'Tanggal tidak diketahui';
  }
  function fillSelect(select, items, placeholder, selectedValue = '') {
    if (!select) return;
    select.replaceChildren();
    if (placeholder !== null) {
      const opt = el('option', '', placeholder);
      opt.value = '';
      select.append(opt);
    }
    (items || []).forEach((item) => {
      const opt = el('option', '', item.name || item.title || `ID ${item.id}`);
      opt.value = String(item.id);
      if (String(item.id) === String(selectedValue)) opt.selected = true;
      select.append(opt);
    });
  }

  function renderOverview(data) {
    overview = data;
    $('library-stat-philosophers').textContent = (data.philosophers || []).length;
    $('library-stat-concepts').textContent = (data.concepts || []).length;
    $('library-stat-relations').textContent = (data.relationships || []).length;
    $('library-stat-timeline').textContent = (data.timeline || []).length;
    $('relation-count').textContent = `${(data.relationships || []).length} hubungan`;
    $('timeline-count').textContent = `${(data.timeline || []).length} peristiwa`;
    renderRelationships(data.relationships || []);
    renderTimeline(data.timeline || []);
    fillSelect($('compare-philosophers'), data.philosophers || [], null);
    fillSelect($('relation-left-id'), data.philosophers || [], null);
    fillSelect($('relation-right-id'), data.philosophers || [], null);
    fillSelect($('timeline-philosopher'), data.philosophers || [], '— Tidak terkait langsung —');
    fillSelect($('timeline-concept'), data.concepts || [], '— Tidak terkait langsung —');
    updateRelationEntityOptions('left');
    updateRelationEntityOptions('right');
  }

  function renderRelationships(items) {
    const target = $('library-relations');
    target.replaceChildren();
    if (!items.length) {
      showEmpty(target, 'Belum ada hubungan yang dipublikasikan.', 'Hubungan akan muncul setelah administrator memeriksa excerpt sumber dan menyetujuinya.');
      return;
    }
    items.forEach((item) => {
      const card = el('article', 'library-card');
      appendText(card, 'div', `${item.left_label}  ↔  ${item.right_label}`, 'relation-entities');
      appendText(card, 'span', relationLabels[item.relation_type] || item.relation_type, 'relation-kind');
      appendText(card, 'h3', item.title);
      appendText(card, 'p', item.description);
      const quote = appendText(card, 'blockquote', item.evidence_excerpt);
      quote.title = 'Excerpt yang telah dicocokkan langsung oleh proses kurasi';
      const source = externalLink(item.source_url, item.source_title || 'Buka sumber');
      card.append(source);
      appendText(card, 'p', `Klasifikasi sumber: ${item.source_authority || 'belum dinilai'}`, 'library-form-note');
      target.append(card);
    });
  }

  function renderTimeline(items) {
    const target = $('library-timeline');
    target.replaceChildren();
    if (!items.length) {
      showEmpty(target, 'Linimasa belum memiliki peristiwa terkurasi.', 'Peristiwa baru hanya tampil setelah bukti dan tanggalnya diperiksa administrator.');
      return;
    }
    items.forEach((event) => {
      const card = el('article', 'timeline-item');
      appendText(card, 'div', `${formatEventDate(event)} · ${event.date_precision || 'presisi tidak dicatat'}`, 'timeline-date');
      appendText(card, 'h3', event.title);
      const subject = [event.philosopher_name, event.concept_name].filter(Boolean).join(' · ');
      if (subject) appendText(card, 'p', subject, 'relation-entities');
      appendText(card, 'p', event.description);
      if (event.source_url) card.append(externalLink(event.source_url, event.source_title || 'Buka sumber'));
      if (event.source_authority) appendText(card, 'p', `Klasifikasi sumber: ${event.source_authority}`, 'library-form-note');
      target.append(card);
    });
  }

  function appendClaims(target, title, claims, sources, { requireRefs = false } = {}) {
    if (!Array.isArray(claims) || !claims.length) return;
    appendText(target, 'h4', title);
    claims.forEach((item) => {
      if (!item || !item.claim) return;
      const row = el('div', 'library-claim');
      appendText(row, 'p', item.claim);
      const refs = (item.source_indexes || []).filter((n) => Number.isInteger(n) && n >= 1 && n <= sources.length);
      if (refs.length) {
        const small = el('small');
        small.textContent = 'Sumber terkait: ';
        refs.forEach((n, index) => {
          const source = sources[n - 1];
          if (index) small.append(document.createTextNode(' · '));
          const link = externalLink(source.url, `[${n}] ${source.title || source.domain || 'Sumber'}`);
          small.append(link);
        });
        row.append(small);
      } else if (requireRefs) {
        appendText(row, 'small', 'Tidak ada sumber yang ditautkan; klaim tidak ditampilkan sebagai fakta terdukung.');
      } else {
        appendText(row, 'small', 'Tidak ada rujukan sumber spesifik yang ditautkan.');
      }
      target.append(row);
    });
  }

  function renderComparison(study, target = $('comparison-result')) {
    target.replaceChildren();
    const result = study.result || {};
    appendText(target, 'div', study.subject_label || 'Perbandingan filosofis', 'section-kicker');
    appendText(target, 'h3', 'Gambaran awal AI');
    appendText(target, 'p', 'Ringkasan orientasi ini merupakan sintesis AI, bukan klaim historis yang telah diverifikasi. Rujukan faktual ditampilkan terpisah di bawah.', 'library-form-note');
    appendText(target, 'p', result.overview || 'Tidak ada ringkasan tersedia.');
    const sources = study.sources || [];
    appendClaims(target, 'Fakta historis dan tekstual', result.historical_facts, sources, { requireRefs: true });
    appendClaims(target, 'Persamaan', result.similarities, sources);
    appendClaims(target, 'Perbedaan', result.differences, sources);
    appendClaims(target, 'Konteks historis', result.historical_contexts, sources);
    appendClaims(target, 'Pembacaan interpretatif (bukan fakta netral)', result.interpretive_readings, sources);
    if ((result.caveats || []).length) {
      appendText(target, 'h4', 'Batasan dan catatan kehati-hatian');
      result.caveats.forEach((c) => appendText(target, 'p', c, 'caveat'));
    }
    if ((result.open_questions || []).length) {
      appendText(target, 'h4', 'Pertanyaan terbuka');
      const list = el('ul');
      result.open_questions.forEach((q) => appendText(list, 'li', q));
      target.append(list);
    }
    const sourceBox = el('div', 'library-sources');
    appendText(sourceBox, 'h4', 'Sumber penelitian');
    appendText(sourceBox, 'p', 'Sumber berikut berasal dari penelusuran web. Penyebutan sumber dan nomor rujukan tidak dengan sendirinya berarti teks primer telah diverifikasi. Periksa halaman sebelum menggunakan klaim sebagai fakta.', 'library-form-note');
    const list = el('ol');
    sources.forEach((source, index) => {
      const li = el('li');
      li.append(el('span', 'source-index', `[${index + 1}]`));
      li.append(externalLink(source.url, source.title || source.domain || 'Sumber'));
      appendText(li, 'small', ` · ${source.authority_class || 'sumber web'} · lead riset`);
      list.append(li);
    });
    sourceBox.append(list);
    target.append(sourceBox);
    appendText(target, 'p', 'Studi ini bersifat privat dan merupakan bahan eksplorasi. Interpretasi AI bukan posisi asli filsuf dan tidak menggantikan pembacaan teks.', 'library-form-note');
  }

  function renderComparisonHistory(items) {
    comparisons = items || [];
    const target = $('comparison-history');
    target.replaceChildren();
    if (!comparisons.length) {
      appendText(target, 'p', 'Belum ada studi perbandingan.', 'muted-copy');
      return;
    }
    comparisons.forEach((study) => {
      const row = el('div', 'history-row');
      const text = el('div');
      appendText(text, 'strong', study.subject_label || `Studi #${study.id}`);
      appendText(text, 'p', `${study.question} · ${new Date(study.created_at).toLocaleString('id-ID')}`);
      const button = el('button', 'button button-outline button-small', 'Buka');
      button.type = 'button';
      button.addEventListener('click', async () => {
        try {
          const data = await api(`/api/library/comparisons/${study.id}`);
          renderComparison(data.study);
          $('comparison-result').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        } catch (error) { alertMessage(error.message, 'error'); }
      });
      row.append(text, button);
      target.append(row);
    });
  }

  function renderOriginalGuide(exploration, target = $('original-text-result')) {
    target.replaceChildren();
    const guide = exploration.guide || {};
    appendText(target, 'div', `${exploration.philosopher_name || 'Filsuf belum ditentukan'} · ${exploration.work_title}`, 'section-kicker');
    appendText(target, 'p', 'Panduan AI ini disusun dari hasil penelusuran yang tersedia. Semua link di bawah masih lead riset; identifikasi karya, metadata, dan pembacaan tetap perlu diperiksa terhadap edisi yang dapat ditelusuri.', 'library-form-note');
    appendText(target, 'h3', guide.work_identification || 'Identifikasi karya');
    appendText(target, 'p', guide.text_availability || 'Ketersediaan teks belum dijelaskan.');
    const fields = [
      ['Konteks historis', guide.historical_context],
      ['Istilah penting', guide.key_terms],
      ['Panduan membaca', guide.reading_guide],
      ['Catatan terjemahan', guide.translation_notes],
      ['Batasan penelitian', guide.limits]
    ];
    fields.forEach(([title, value]) => {
      if (value === undefined || value === null || value === '') return;
      appendText(target, 'h4', title);
      if (Array.isArray(value)) {
        const list = el('ul');
        value.forEach((item) => {
          if (typeof item === 'object' && item) appendText(list, 'li', item.term ? `${item.term}: ${item.description || ''}` : JSON.stringify(item));
          else appendText(list, 'li', item);
        });
        target.append(list);
      } else if (typeof value === 'object') {
        const list = el('ul');
        Object.entries(value).forEach(([key, item]) => appendText(list, 'li', `${key}: ${typeof item === 'string' ? item : JSON.stringify(item)}`));
        target.append(list);
      } else appendText(target, 'p', value);
    });
    const sources = exploration.sources || [];
    const sourceBox = el('div', 'library-sources');
    appendText(sourceBox, 'h4', 'Lead sumber yang ditemukan');
    appendText(sourceBox, 'p', 'Semua URL di bawah ini merupakan lead riset yang belum diverifikasi sebagai bukti edisi atau teks primer.', 'library-form-note');
    const list = el('ol');
    sources.forEach((source, index) => {
      const li = el('li');
      li.append(el('span', 'source-index', `[${index + 1}]`), externalLink(source.url, source.title || source.domain || 'Sumber'));
      appendText(li, 'small', ' · lead riset belum terverifikasi');
      list.append(li);
    });
    sourceBox.append(list);
    target.append(sourceBox);
  }

  function renderExplorationHistory(items) {
    explorations = items || [];
    const target = $('original-text-history');
    target.replaceChildren();
    if (!explorations.length) {
      appendText(target, 'p', 'Belum ada eksplorasi karya asli.', 'muted-copy');
      return;
    }
    explorations.forEach((item) => {
      const row = el('div', 'history-row');
      const text = el('div');
      appendText(text, 'strong', `${item.philosopher_name || 'Filsuf tidak ditentukan'} · ${item.work_title}`);
      appendText(text, 'p', `${item.question || 'Tanpa pertanyaan khusus'} · ${new Date(item.created_at).toLocaleString('id-ID')}`);
      const button = el('button', 'button button-outline button-small', 'Buka');
      button.type = 'button';
      button.addEventListener('click', () => renderOriginalGuide(item));
      row.append(text, button);
      target.append(row);
    });
  }

  function getItemLabel(type, id) {
    const numericId = Number(id);
    if (type === 'philosopher') return overview.philosophers.find((x) => x.id === numericId)?.name || `Filsuf #${id}`;
    if (type === 'concept') return overview.concepts.find((x) => x.id === numericId)?.name || `Konsep #${id}`;
    if (type === 'daily_entry') {
      const item = overview.entries.find((x) => x.id === numericId);
      return item ? `${item.publication_date} · ${item.philosopher}` : `Entri #${id}`;
    }
    if (type === 'comparison') return comparisons.find((x) => x.id === numericId)?.subject_label || `Studi #${id}`;
    if (type === 'text_exploration') {
      const item = explorations.find((x) => x.id === numericId);
      return item ? `${item.philosopher_name} · ${item.work_title}` : `Eksplorasi #${id}`;
    }
    return `Materi #${id}`;
  }


  function renderCollections(items) {
    collections = items || [];
    const target = $('collections-list');
    target.replaceChildren();
    if (!collections.length) {
      showEmpty(target, 'Belum ada koleksi pribadi.', 'Buat koleksi pertama untuk mengelompokkan materi yang ingin Anda baca kembali.');
      return;
    }
    collections.forEach((collection) => {
      const card = el('article', 'collection-card');
      appendText(card, 'h3', collection.title);
      appendText(card, 'p', `${collection.description || 'Tanpa deskripsi'} · ${collection.item_count} materi`);
      const itemsBox = el('div');
      (collection.items || []).forEach((item) => {
        const row = el('div', 'collection-item');
        const label = el('div');
        appendText(label, 'strong', getItemLabel(item.item_type, item.item_id));
        appendText(label, 'small', `${typeLabels[item.item_type] || item.item_type} · ID ${item.item_id}${item.notes ? ` · ${item.notes}` : ''}`);
        const remove = el('button', '', 'Hapus');
        remove.type = 'button';
        remove.addEventListener('click', async () => {
          try {
            await api(`/api/library/collections/${collection.id}/items/${item.id}`, { method: 'DELETE' });
            await loadCollections();
            alertMessage('Materi dihapus dari koleksi.', 'success');
          } catch (error) { alertMessage(error.message, 'error'); }
        });
        row.append(label, remove);
        itemsBox.append(row);
      });
      if (!(collection.items || []).length) appendText(itemsBox, 'p', 'Koleksi ini belum berisi materi.', 'collection-empty');
      card.append(itemsBox);
      const addForm = el('form', 'collection-add-form');
      const typeLabel = el('label');
      appendText(typeLabel, 'span', 'Jenis materi');
      const typeSelect = el('select');
      typeSelect.dataset.collectionType = String(collection.id);
      Object.entries(typeLabels).forEach(([value, text]) => {
        const option = el('option', '', text); option.value = value; typeSelect.append(option);
      });
      typeLabel.append(typeSelect);
      const idLabel = el('label');
      appendText(idLabel, 'span', 'Materi');
      const itemSelect = el('select');
      idLabel.append(itemSelect);
      const noteLabel = el('label');
      appendText(noteLabel, 'span', 'Catatan (opsional)');
      const note = el('input'); note.maxLength = 1000; note.placeholder = 'Catatan pribadi'; noteLabel.append(note);
      const addButton = el('button', 'button button-outline button-small', 'Tambahkan'); addButton.type = 'submit';
      typeSelect.addEventListener('change', () => {
        const type = typeSelect.value;
        const mapping = { daily_entry: overview.entries || [], philosopher: overview.philosophers || [], concept: overview.concepts || [], comparison: comparisons || [], text_exploration: explorations || [] };
        const options = (mapping[type] || []).map((item) => ({ id: item.id, name: type === 'daily_entry' ? `${item.publication_date} · ${item.philosopher}` : (item.name || item.subject_label || `${item.philosopher_name || ''} · ${item.work_title || ''}`) }));
        fillSelect(itemSelect, options, 'Pilih materi');
      });
      typeSelect.dispatchEvent(new Event('change'));
      addForm.append(typeLabel, idLabel, noteLabel, addButton);
      addForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!itemSelect.value) { alertMessage('Pilih materi terlebih dahulu.', 'error'); return; }
        try {
          await api(`/api/library/collections/${collection.id}/items`, {
            method: 'POST', body: JSON.stringify({ item_type: typeSelect.value, item_id: Number(itemSelect.value), notes: note.value })
          });
          await loadCollections();
          alertMessage('Materi ditambahkan ke koleksi.', 'success');
        } catch (error) { alertMessage(error.message, 'error'); }
      });
      card.append(addForm);
      target.append(card);
    });
  }

  async function loadCollections() {
    const data = await api('/api/library/collections');
    renderCollections(data.items || []);
  }
  async function loadHistories() {
    const [comparisonData, explorationData] = await Promise.all([
      api('/api/library/comparisons'), api('/api/library/original-text')
    ]);
    renderComparisonHistory(comparisonData.items || []);
    renderExplorationHistory(explorationData.items || []);
  }

  async function submitComparison(event) {
    event.preventDefault(); clearAlert();
    const button = $('compare-submit');
    const ids = Array.from($('compare-philosophers').selectedOptions).map((option) => Number(option.value));
    const question = $('compare-question').value.trim();
    if (ids.length < 2 || ids.length > 4) { alertMessage('Pilih dua sampai empat filsuf.', 'error'); return; }
    setBusy(button, true, 'Menelusuri sumber dan menyusun perbandingan…');
    try {
      const data = await api('/api/library/compare', { method: 'POST', body: JSON.stringify({ philosopher_ids: ids, question }) });
      renderComparison(data.study);
      await loadHistories();
      await loadCollections();
      alertMessage(data.message || 'Perbandingan selesai dan disimpan secara privat.', 'success');
    } catch (error) { alertMessage(error.message, 'error'); }
    finally { setBusy(button, false); }
  }

  async function submitOriginalText(event) {
    event.preventDefault(); clearAlert();
    const button = $('original-submit');
    const payload = {
      philosopher_name: $('original-philosopher').value.trim(),
      work_title: $('original-work-title').value.trim(),
      original_language: $('original-language').value.trim(),
      question: $('original-question').value.trim()
    };
    setBusy(button, true, 'Mencari sumber karya…');
    try {
      const data = await api('/api/library/original-text', { method: 'POST', body: JSON.stringify(payload) });
      renderOriginalGuide(data.exploration);
      await loadHistories();
      await loadCollections();
      alertMessage(data.message || 'Panduan eksplorasi disimpan sebagai bahan riset.', 'success');
    } catch (error) { alertMessage(error.message, 'error'); }
    finally { setBusy(button, false); }
  }

  async function submitCollection(event) {
    event.preventDefault();
    const title = $('collection-title').value.trim();
    const description = $('collection-description').value.trim();
    try {
      await api('/api/library/collections', { method: 'POST', body: JSON.stringify({ title, description }) });
      $('collection-title').value = ''; $('collection-description').value = '';
      await loadCollections();
      alertMessage('Koleksi pribadi berhasil dibuat.', 'success');
    } catch (error) { alertMessage(error.message, 'error'); }
  }

  function updateRelationEntityOptions(side) {
    const type = $(`relation-${side}-type`).value;
    const items = type === 'philosopher' ? overview.philosophers : overview.concepts;
    fillSelect($(`relation-${side}-id`), items || [], 'Pilih entitas');
  }

  async function submitRelationship(event) {
    event.preventDefault();
    const payload = {
      left_type: $('relation-left-type').value, left_id: $('relation-left-id').value,
      right_type: $('relation-right-type').value, right_id: $('relation-right-id').value,
      relation_type: $('relation-type').value, title: $('relation-title').value.trim(),
      description: $('relation-description').value.trim(), evidence_excerpt: $('relation-excerpt').value.trim(),
      source_url: $('relation-source-url').value.trim(), source_title: $('relation-source-title').value.trim()
    };
    try {
      await api('/api/library/admin/relationships', { method: 'POST', body: JSON.stringify(payload) });
      $('relationship-create-form').reset();
      updateRelationEntityOptions('left'); updateRelationEntityOptions('right');
      await loadAdminCuration();
      alertMessage('Hubungan disimpan sebagai usulan dan menunggu verifikasi sumber.', 'success');
    } catch (error) { alertMessage(error.message, 'error'); }
  }

  async function submitTimeline(event) {
    event.preventDefault();
    const payload = {
      philosopher_id: $('timeline-philosopher').value,
      concept_id: $('timeline-concept').value,
      year_start: $('timeline-year-start').value, year_end: $('timeline-year-end').value,
      date_precision: $('timeline-precision').value, event_type: $('timeline-event-type').value,
      date_label: $('timeline-date-label').value.trim(), title: $('timeline-title').value.trim(),
      description: $('timeline-description').value.trim(), evidence_excerpt: $('timeline-excerpt').value.trim(),
      source_url: $('timeline-source-url').value.trim(), source_title: $('timeline-source-title').value.trim()
    };
    try {
      await api('/api/library/admin/timeline', { method: 'POST', body: JSON.stringify(payload) });
      $('timeline-create-form').reset();
      await loadAdminCuration();
      alertMessage('Peristiwa disimpan sebagai usulan dan menunggu verifikasi sumber.', 'success');
    } catch (error) { alertMessage(error.message, 'error'); }
  }

  function renderPending(target, items, kind) {
    target.replaceChildren();
    if (!items.length) { appendText(target, 'p', 'Tidak ada usulan yang menunggu tinjauan.', 'muted-copy'); return; }
    items.forEach((item) => {
      const card = el('article', 'review-card');
      appendText(card, 'h4', item.title);
      appendText(card, 'p', item.description || item.date_label || 'Tanpa deskripsi');
      appendText(card, 'p', item.source_title || item.source_url);
      appendText(card, 'blockquote', item.evidence_excerpt);
      card.append(externalLink(item.source_url, 'Buka sumber yang akan diperiksa'));
      const actions = el('div', 'review-actions');
      const note = el('textarea'); note.placeholder = 'Catatan keputusan (opsional)'; note.maxLength = 2000;
      const approve = el('button', 'button button-small', 'Setujui setelah pemeriksaan'); approve.type = 'button';
      const reject = el('button', 'button button-outline button-small', 'Tolak'); reject.type = 'button';
      const decide = async (decision) => {
        approve.disabled = true; reject.disabled = true;
        try {
          await api(`/api/library/admin/${kind}/${item.id}/decision`, { method: 'POST', body: JSON.stringify({ decision, note: note.value }) });
          await loadOverview();
          await loadAdminCuration();
          alertMessage(decision === 'approved' ? 'Usulan disetujui setelah kecocokan sumber langsung.' : 'Usulan ditolak.', 'success');
        } catch (error) {
          approve.disabled = false; reject.disabled = false;
          alertMessage(error.message, 'error');
        }
      };
      approve.addEventListener('click', () => decide('approved'));
      reject.addEventListener('click', () => decide('rejected'));
      actions.append(note, approve, reject);
      card.append(actions);
      target.append(card);
    });
  }

  async function loadAdminCuration() {
    try {
      const me = await api('/api/me');
      if (!me.is_admin) {
        $('library-admin').hidden = true;
        return;
      }
      $('library-admin').hidden = false;
      const data = await api('/api/library/admin/curation');
      overview.admin = data;
      renderPending($('pending-relationships'), data.relationships || [], 'relationships');
      renderPending($('pending-timeline'), data.timeline_events || [], 'timeline');
      // Admin may select inactive/legacy philosophers and approved concepts for historical curation.
      fillSelect($('relation-left-id'), data.philosophers || [], 'Pilih entitas');
      fillSelect($('relation-right-id'), data.philosophers || [], 'Pilih entitas');
      fillSelect($('timeline-philosopher'), data.philosophers || [], '— Tidak terkait langsung —');
      fillSelect($('timeline-concept'), data.concepts || [], '— Tidak terkait langsung —');
      updateRelationEntityOptions('left'); updateRelationEntityOptions('right');
      // When the concept type is selected, draw from the approved concepts list.
    } catch (error) {
      if (error.status === 403 || error.status === 401) {
        $('library-admin').hidden = true;
      } else {
        $('library-admin').hidden = false;
        console.warn('Panel kurasi tidak tersedia:', error.message);
        alertMessage(`Panel kurasi administrator tidak dapat dimuat: ${error.message}`, 'error');
      }
    }
  }

  async function loadOverview() {
    try {
      const data = await api('/api/library/overview');
      renderOverview(data);
    } catch (error) {
      alertMessage(`Perpustakaan tidak dapat dimuat: ${error.message}`, 'error');
    }
  }

  async function init() {
    $('library-compare-form').addEventListener('submit', submitComparison);
    $('original-text-form').addEventListener('submit', submitOriginalText);
    $('collection-create-form').addEventListener('submit', submitCollection);
    $('relation-left-type').addEventListener('change', () => updateRelationEntityOptions('left'));
    $('relation-right-type').addEventListener('change', () => updateRelationEntityOptions('right'));
    $('relationship-create-form').addEventListener('submit', submitRelationship);
    $('timeline-create-form').addEventListener('submit', submitTimeline);
    await loadOverview();
    const historyResult = await Promise.allSettled([loadHistories()]);
    if (historyResult[0].status === 'rejected') console.warn('Riwayat eksplorasi belum dapat dimuat.', historyResult[0].reason);
    try { await loadCollections(); } catch (error) { alertMessage(`Koleksi tidak dapat dimuat: ${error.message}`, 'error'); }
    await loadAdminCuration();
  }

  document.addEventListener('DOMContentLoaded', init);
})();
