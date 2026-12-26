(() => {
  const { api, el, formatDate, sourceList } = window.TDP;
  const $ = id => document.getElementById(id);
  let currentEntry = null;
  let archiveDates = [];
  let timezone = 'Asia/Jakarta';

  function setEmpty(message) {
    $('daily-state').classList.add('hidden');
    $('daily-entry').classList.add('hidden');
    $('no-entry').classList.remove('hidden');
    if (message) $('no-entry').querySelector('p').textContent = message;
  }

  function renderEntry(entry, requestedDate, fallback) {
    if (!entry) { setEmpty(); return; }
    currentEntry = entry;
    $('no-entry').classList.add('hidden');
    $('daily-state').classList.add('hidden');
    $('daily-entry').classList.remove('hidden');
    const p = entry.philosopher || {};
    $('entry-date-label').textContent = fallback ? `ENTRI TERAKHIR TERSEDIA · ${formatDate(entry.publication_date, 'id-ID', timezone).toUpperCase()}` : formatDate(entry.publication_date, 'id-ID', timezone).toUpperCase();
    $('philosopher-period').textContent = `${p.historical_period || ''} · ${p.philosophical_tradition || ''}`;
    $('philosopher-name').textContent = p.name || 'Filsuf tidak diketahui';
    $('philosopher-tradition').textContent = p.category || '';
    const verified = entry.verification_status === 'verified';
    $('verification-badge').textContent = verified ? 'BUKTI SUMBER PRIMER COCOK' : 'BUKTI SUMBER SEKUNDER COCOK';
    $('verification-badge').className = `verification-badge${verified ? '' : ' partial'}`;
    const original = $('daily-original');
    if (entry.content_type === 'direct_quote' && entry.original_text) {
      original.textContent = `“${entry.original_text}”`;
      original.classList.remove('hidden');
      $('daily-translation').textContent = entry.translated_text;
      $('text-type-label').textContent = 'KUTIPAN LANGSUNG · TERJEMAHAN BAHASA INDONESIA';
      $('language-review-note').textContent = 'Terjemahan disusun dengan bantuan AI dan belum ditinjau secara independen oleh penelaah manusia.';
      if (entry.source_text_note) $('text-type-label').textContent += ` · ${entry.source_text_note}`;
    } else {
      original.classList.add('hidden');
      $('daily-translation').textContent = entry.translated_text;
      $('text-type-label').textContent = 'PARAFRASA · BUKAN KUTIPAN LANGSUNG';
      $('language-review-note').textContent = 'Parafrasa disusun dengan bantuan AI; kesetiaan maknanya terhadap konteks sumber tetap perlu ditelaah.';
      if (entry.source_text_note) $('text-type-label').textContent += ` · ${entry.source_text_note}`;
    }
    $('original-work').textContent = entry.original_work || 'Karya sumber belum dapat diidentifikasi secara spesifik';
    $('passage-reference').textContent = entry.passage_reference || '';
    sourceList(entry.sources, $('source-list'));
    $('original-language-value').textContent = entry.original_language || 'Belum dipastikan dari bukti metadata';
    $('source-language-value').textContent = entry.source_text_language || 'Belum dipastikan dari bukti metadata';
    $('translation-author-value').textContent = entry.translation_author || 'Belum dipastikan dari bukti metadata';
    $('source-edition-value').textContent = entry.source_edition || 'Belum dipastikan dari bukti metadata';
    $('metadata-review-note').textContent = entry.metadata_review_status === 'source_metadata_supported_pending_human'
      ? 'Metadata memiliki bukti teks verbatim, tetapi identifikasi edisi dan penerjemah tetap memerlukan pemeriksaan manusia.'
      : 'Metadata edisi, bahasa, atau penerjemah belum dapat dibuktikan secara verbatim. Jangan menganggap kolom yang belum terisi sebagai fakta.';
    $('evidence-excerpt-value').textContent = entry.evidence_excerpt || 'Bukti teks tidak tersedia.';
    const evidenceLink = $('evidence-source-link');
    if (entry.evidence_source_url) {
      evidenceLink.href = window.TDP.safeUrl(entry.evidence_source_url);
      evidenceLink.textContent = entry.evidence_source_title ? `Buka ${entry.evidence_source_title} →` : 'Buka halaman sumber bukti →';
      evidenceLink.classList.remove('hidden');
    } else {
      evidenceLink.href = '#'; evidenceLink.textContent = 'URL sumber bukti belum ditetapkan'; evidenceLink.classList.add('hidden');
    }
    $('metadata-evidence-value').textContent = entry.metadata_evidence_excerpt
      ? `Bukti metadata: “${entry.metadata_evidence_excerpt}”`
      : 'Tidak ada kutipan metadata edisi/bahasa/penerjemah yang tersimpan.';
    const semanticLabels = {
      ai_assessed_faithful_human_review_required: 'AI tidak menemukan masalah utama dalam pemeriksaan awal. Ini bukan pengesahan manusia.',
      ai_found_concerns_human_review_required: 'AI menemukan hal yang memerlukan pemeriksaan manusia.',
      ai_context_insufficient_human_review_required: 'Konteks sumber belum cukup untuk penilaian semantik AI.',
      ai_review_unavailable_human_review_required: 'Penilaian semantik AI tidak tersedia.',
      ai_found_unsupported_meaning: 'AI menemukan makna yang tidak didukung. Kandidat ini seharusnya tidak diterbitkan.',
      legacy_not_assessed: 'Entri lama belum memiliki pemeriksaan semantik pada sistem versi ini.',
      human_review_required: 'Belum ada penilaian semantik yang dapat digunakan.',
      ai_assessment_stale_after_editorial_revision: 'Penilaian AI sebelumnya merujuk pada versi parafrasa yang lebih lama dan tidak berlaku untuk teks saat ini. Versi sekarang memiliki persetujuan editorial manusia yang tercatat terpisah.'
    };
    $('semantic-review-value').textContent = `${semanticLabels[entry.semantic_review_status] || 'Status penilaian semantik belum dikenali.'} ${entry.semantic_review_notes || ''}`.trim();
    const editorialLabels = {
      approved: 'TELAH DITINJAU MANUSIA: administrator mencatat persetujuan editorial.',
      needs_revision: 'PERLU REVISI: tinjauan manusia mencatat bahwa entri memerlukan perbaikan.',
      rejected: 'DITOLAK: entri tidak ditampilkan kepada pembaca.',
      pending_human_review: 'TINJAUAN MANUSIA BELUM SELESAI. Status verifikasi sumber tidak sama dengan persetujuan editorial.'
    };
    $('editorial-review-value').textContent = `${editorialLabels[entry.editorial_review_status] || 'Status editorial belum dicatat.'} ${entry.editorial_review_notes || ''}`.trim();
    $('verification-note').textContent = entry.verification_note || '';
    $('bookmark-button').textContent = entry.bookmarked ? '♥ Tersimpan' : '♡ Simpan';
    $('bookmark-button').dataset.saved = entry.bookmarked ? 'true' : 'false';
    $('bookmark-button').disabled = false;
    if (fallback) {
      $('entry-date-label').textContent = `TERAKHIR TERSEDIA · ${formatDate(entry.publication_date, 'id-ID', timezone).toUpperCase()}`;
    }
    updateNavigation(entry.publication_date);
  }

  function updateNavigation(dateValue) {
    const index = archiveDates.indexOf(dateValue);
    $('prev-day').disabled = index < 0 || index >= archiveDates.length - 1;
    $('next-day').disabled = index <= 0;
    $('prev-day').dataset.date = index >= 0 && index < archiveDates.length - 1 ? archiveDates[index + 1] : '';
    $('next-day').dataset.date = index > 0 ? archiveDates[index - 1] : '';
  }

  async function loadDate(dateValue) {
    $('daily-entry').classList.add('hidden');
    $('no-entry').classList.add('hidden');
    $('daily-state').classList.remove('hidden');
    $('daily-state').innerHTML = '<span class="loading-dot"></span> Memuat entri…';
    try {
      const data = await api(`/api/daily${dateValue ? `?date=${encodeURIComponent(dateValue)}` : ''}`);
      $('today-date').textContent = formatDate(data.requested_date, 'id-ID', timezone);
      if (data.today_available) renderEntry(data.entry, data.requested_date, false);
      else if (data.entry && !dateValue) {
        renderEntry(data.entry, data.requested_date, true);
        const note = $('verification-note');
        note.textContent = `Belum ada entri untuk ${formatDate(data.requested_date, 'id-ID', timezone)}. ${note.textContent}`;
      } else if (data.entry) renderEntry(data.entry, data.requested_date, false);
      else setEmpty();
    } catch (error) { setEmpty(error.message); }
  }

  async function init() {
    try {
      const status = await api('/api/status');
      timezone = status.timezone || timezone;
      const d = new Date();
      $('today-date').textContent = new Intl.DateTimeFormat('id-ID', { day: 'numeric', month: 'long', year: 'numeric', timeZone: timezone }).format(d);
    } catch (_) { }
    try { const a = await api('/api/dates'); archiveDates = a.dates || []; }
    catch (_) { archiveDates = []; }
    const requestedFromUrl = new URLSearchParams(window.location.search).get('date');
    await loadDate(requestedFromUrl || null);
    $('bookmark-button').addEventListener('click', async () => {
      if (!currentEntry) return;
      const button = $('bookmark-button'); button.disabled = true;
      try {
        const result = await api(`/api/bookmarks/${currentEntry.id}/toggle`, { method: 'POST', body: '{}' });
        currentEntry.bookmarked = result.bookmarked;
        button.textContent = result.bookmarked ? '♥ Tersimpan' : '♡ Simpan';
        button.dataset.saved = result.bookmarked ? 'true' : 'false';
      } catch (error) { button.textContent = error.message; }
      finally { button.disabled = false; }
    });
    ['prev-day', 'next-day'].forEach(id => $(id).addEventListener('click', () => {
      const target = $(id).dataset.date;
      if (target) loadDate(target);
    }));
  }
  init();
})();
