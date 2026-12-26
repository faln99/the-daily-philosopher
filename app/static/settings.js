(() => {
  const { api, el, formatDate, safeUrl } = window.TDP;
  const $ = id => document.getElementById(id);
  let settings = null;

  function statusLine(label, ready) {
    const span = el('span', ready ? 'status-good' : 'status-bad', `${ready ? '●' : '○'} ${label}: ${ready ? 'key tersedia' : 'belum dikonfigurasi'}`);
    return span;
  }

  function renderCategories(categories) {
    const root = $('category-toggles'); root.replaceChildren();
    categories.forEach(category => {
      const label = el('label','category-option');
      const left = el('span'); left.append(el('strong','',category.name)); left.append(el('small','',category.period));
      const toggle = el('input'); toggle.type='checkbox'; toggle.checked=!!category.active; toggle.dataset.category=category.key;
      label.append(left,toggle); root.append(label);
    });
  }

  function renderLogs(logs) {
    const root = $('generation-log-list'); root.replaceChildren();
    if (!logs.length) { root.textContent = 'Belum ada proses generasi yang tercatat.'; return; }
    logs.forEach(log => {
      const row = el('div','log-item');
      const strong = el('strong','',`${log.date} · ${log.status.toUpperCase()}`);
      row.append(strong,el('span','',log.message || '')); root.append(row);
    });
  }

  async function load() {
    try {
      settings = await api('/api/settings');
      $('pref-language').value = settings.user.language || 'id';
      $('pref-density').value = settings.user.reading_density || 'comfortable';
      $('pref-text-size').value = settings.user.reading_text_size || 'normal';
      document.body.classList.remove('reading-text-small', 'reading-text-large');
      if (settings.user.reading_text_size === 'small') document.body.classList.add('reading-text-small');
      if (settings.user.reading_text_size === 'large') document.body.classList.add('reading-text-large');
      $('pref-notifications').checked = !!settings.user.notifications_enabled;
      $('pref-notification-time').value = settings.user.notification_time || '08:00';
      document.body.classList.toggle('density-compact', $('pref-density').value === 'compact');
      if (settings.is_admin) {
        $('admin-settings').classList.remove('hidden');
        $('global-timezone').value = settings.global.timezone || 'Asia/Jakarta';
        $('global-generation-time').value = settings.global.daily_generation_time || '05:30';
        renderCategories(settings.global.categories || []);
        await loadStatus();
        await loadLogs();
        await loadResearchInsights();
        await loadResearchIntelligence();
        await loadMaintenance();
      }
      runReminderCheck();
    } catch (error) { $('user-settings-message').textContent = error.message; }
  }

  async function loadStatus() {
    try {
      const status = await api('/api/status');
      const root = $('api-status'); root.replaceChildren(
        statusLine('Tavily Search',status.web_search_configured),
        statusLine(status.ai_provider_label || status.ai_provider || 'AI provider',status.ai_configured),
        statusLine('Riset siap',status.research_ready)
      );
      const model = el('p','',`Provider terpilih: ${status.ai_provider_label || status.ai_provider || 'belum diketahui'}${status.ai_model ? ` · Model: ${status.ai_model}` : ''}.`);
      const note = el('p','',status.research_ready ? 'Key dan ID model sudah tersedia. Validitas koneksi baru dipastikan saat permintaan riset nyata berhasil.' : (status.ai_configuration_note || 'Riset otomatis tidak akan menerbitkan konten sampai konfigurasi Tavily dan provider AI tersedia di file .env.'));
      root.append(model,note);
    } catch (error) { $('api-status').textContent = error.message; }
  }

  async function loadLogs() {
    try { const data = await api('/api/admin/generation-log'); renderLogs(data.items || []); }
    catch (error) { $('generation-log-list').textContent = error.message; }
  }

  const qualityLabels = {
    primary_text_with_matching_excerpt: 'Teks primer · excerpt cocok',
    primary_text_read_no_matching_excerpt: 'Teks primer dibaca · excerpt belum cocok',
    scholarly_secondary_with_matching_excerpt: 'Akademis sekunder · excerpt cocok',
    scholarly_secondary_read: 'Akademis sekunder dibaca',
    unassessed_university_repository: 'Repositori universitas belum dinilai',
    supporting_web_text: 'Teks web pendukung',
    unreadable_or_snippet_only: 'Tidak terbaca / cuplikan saja',
    legacy_unassessed: 'Sumber lama · belum dinilai',
    unassessed: 'Belum dinilai'
  };
  const memoryStatusLabels = {
    published: 'Diterbitkan', duplicate_published: 'Duplikat arsip',
    duplicate_prior_candidate: 'Duplikat kandidat sebelumnya', semantic_rejected: 'Ditolak: makna',
    insufficient_evidence: 'Bukti belum cukup', research_failed: 'Riset gagal',
    semantic_duplicate: 'Duplikat konseptual'
  };

  function renderCountList(rootId, items, labelKey='label') {
    const root = $(rootId); root.replaceChildren();
    if (!items || !items.length) { root.textContent = 'Belum ada data pada rentang ini.'; return; }
    items.forEach(item => {
      const row = el('div','research-count-row');
      row.append(el('span','',item[labelKey] || item.tier || item.status || 'Tidak diketahui'));
      row.append(el('strong','',String(item.count || 0)));
      root.append(row);
    });
  }

  function renderResearchInsights(data) {
    const diversity = data.diversity || {};
    $('research-insights-overview').replaceChildren();
    [
      ['Publikasi', diversity.total_publications || 0],
      ['Filsuf berbeda', diversity.unique_philosophers || 0],
      ['Keluarga tradisi', diversity.unique_tradition_families || 0],
      ['Kandidat riset tersimpan', data.research_memory?.total_candidates || 0]
    ].forEach(([label,value]) => {
      const card = el('div','research-stat-card');
      card.append(el('strong','',String(value)),el('span','',label));
      $('research-insights-overview').append(card);
    });
    renderCountList('research-insights-categories', diversity.categories || []);
    renderCountList('research-insights-traditions', diversity.traditions || []);
    renderCountList('research-insights-sources', (data.source_quality_counts || []).map(item => ({label: qualityLabels[item.tier] || item.tier, count: item.count})));
    renderCountList('research-insights-candidate-sources', (data.candidate_source_quality_counts || []).map(item => ({label: qualityLabels[item.tier] || item.tier, count: item.count})));
    renderCountList('research-insights-outcomes', (data.research_memory?.outcomes || []).map(item => ({label: memoryStatusLabels[item.status] || item.status, count: item.count})));
    const root = $('research-memory-list'); root.replaceChildren();
    const rows = data.research_memory?.recent_items || [];
    if (!rows.length) { root.textContent = 'Belum ada kandidat yang tercatat oleh Research Memory v0.3.0.'; return; }
    rows.forEach(item => {
      const card = el('article','research-memory-item');
      const heading = el('strong','',`${item.target_date || ''} · ${item.philosopher_name || 'Filsuf tidak tersedia'} · ${memoryStatusLabels[item.decision_status] || item.decision_status}`);
      card.append(heading);
      if (item.topic_label) card.append(el('p','',item.topic_label));
      if (item.idea_summary) card.append(el('p','',item.idea_summary));
      if (item.decision_reason) card.append(el('small','',item.decision_reason));
      const sourceRows = Array.isArray(item.source_quality_report) ? item.source_quality_report : [];
      if (sourceRows.length) {
        const sourceList = el('div','research-memory-sources');
        sourceRows.slice(0,8).forEach(source => {
          const line = el('div','research-memory-source-line');
          line.append(el('span','',source.title || source.url || 'Sumber tanpa judul'));
          line.append(el('small','',qualityLabels[source.quality_tier] || source.quality_tier || 'Belum dinilai'));
          if (source.url) {
            const link = el('a','','Buka');
            link.href = safeUrl(source.url); link.target = '_blank'; link.rel = 'noopener noreferrer';
            line.append(link);
          }
          sourceList.append(line);
        });
        card.append(sourceList);
      }
      if (item.source_url && !sourceRows.some(source => source.url === item.source_url)) {
        const link = el('a','','Buka sumber bukti kandidat');
        link.href = safeUrl(item.source_url); link.target = '_blank'; link.rel = 'noopener noreferrer';
        card.append(link);
      }
      root.append(card);
    });
  }

  async function loadResearchInsights() {
    const days = $('research-insights-window').value || '90';
    $('research-insights-overview').textContent = 'Memuat distribusi publikasi dan memori riset…';
    try {
      const data = await api(`/api/admin/research-insights?days=${encodeURIComponent(days)}`);
      renderResearchInsights(data);
    } catch (error) { $('research-insights-overview').textContent = error.message; }
  }

  function renderIntelList(rootId, items, labelKey='name', extraKey='') {
    const root = $(rootId); root.replaceChildren(); root.classList.add('research-intel-list');
    if (!items || !items.length) { root.textContent = 'Belum ada kekosongan atau data untuk ditampilkan.'; return; }
    items.slice(0, 18).forEach(item => {
      const row = el('div','research-intel-list-item');
      const title = el('span','',item[labelKey] || 'Tidak diketahui');
      row.append(title);
      if (extraKey && item[extraKey] !== undefined) row.append(el('small','',String(item[extraKey])));
      root.append(row);
    });
  }

  function renderResearchIntelligence(data) {
    const coverage = data.coverage || {};
    const overview = $('research-intelligence-overview'); overview.replaceChildren();
    [
      ['Publikasi yang terlihat pembaca',coverage.visible_publications || 0],
      ['Filsuf terwakili',`${coverage.represented_philosophers || 0} / ${coverage.catalogue_philosophers || 0}`],
      ['Konsep disetujui',coverage.concept_count_approved || 0],
      ['Pemetaan menunggu tinjauan',coverage.concept_mapping_pending || 0],
      ['Arsip dalam rentang',coverage.editorial_analytics?.total_archived_entries_in_window || 0],
      ['Perlu revisi editorial',(coverage.editorial_analytics?.editorial_statuses?.needs_revision || 0) + (coverage.editorial_analytics?.editorial_statuses?.pending_human_review || 0)]
    ].forEach(([label,value]) => {
      const card = el('div','research-intel-stat');
      card.append(el('strong','',String(value)),el('span','',label)); overview.append(card);
    });
    renderIntelList('research-gap-categories',coverage.unrepresented_categories || [],'name','period');
    renderIntelList('research-gap-philosophers',coverage.unrepresented_philosophers || [],'name','tradition_family');
    renderIntelList('research-gap-concepts',coverage.approved_concept_gaps || [],'name','domain');
    if (coverage.editorial_analytics) {
      const editorialCounts = coverage.editorial_analytics.editorial_statuses || {};
      const note = el('small','',`Status editorial: approved ${editorialCounts.approved || 0} · needs_revision ${editorialCounts.needs_revision || 0} · rejected ${editorialCounts.rejected || 0} · pending ${editorialCounts.pending_human_review || 0}.`);
      $('research-intelligence-overview').append(note);
    }

    const graphRoot = $('research-knowledge-graph'); graphRoot.replaceChildren();
    const graph = data.knowledge_graph || {};
    const nodes = graph.nodes || []; const edges = graph.edges || [];
    graphRoot.append(el('p','',`${nodes.filter(n=>n.type==='concept').length} konsep · ${nodes.filter(n=>n.type==='entry').length} entri · ${nodes.filter(n=>n.type==='philosopher').length} filsuf · ${edges.length} hubungan dokumenter`));
    if (graph.edge_policy) graphRoot.append(el('small','',graph.edge_policy));
    if (!nodes.length) graphRoot.append(el('p','','Peta belum memiliki pemetaan yang disetujui. Jalankan ekstraksi konsep, lalu tinjau usulannya.'));
    else {
      const conceptNodes = nodes.filter(n=>n.type==='concept').slice(0,20);
      conceptNodes.forEach(node => graphRoot.append(el('div','research-intel-list-item',node.label)));
    }

    const suggestionRoot = $('research-concept-suggestions'); suggestionRoot.replaceChildren();
    const suggestions = data.concept_suggestions || [];
    if (!suggestions.length) suggestionRoot.textContent = 'Belum ada usulan pemetaan konsep yang menunggu tinjauan.';
    suggestions.forEach(item => {
      const card = el('article','research-intel-card');
      card.append(el('strong','',`${item.concept?.name || 'Konsep'} · ${item.philosopher_name || 'Filsuf'} · ${item.publication_date || ''}`));
      if (item.concept?.description) card.append(el('p','',item.concept.description));
      if (item.mapping_note) card.append(el('p','',item.mapping_note));
      card.append(el('small','',`Domain: ${item.concept?.domain || 'belum ditentukan'} · Confidence AI: ${item.confidence || 'low'} · status: usulan`));
      if (item.evidence_anchor) card.append(el('small','',`Jangkar teks yang cocok: “${item.evidence_anchor}”`));
      else card.append(el('small','', 'Tidak ada jangkar verbatim yang cocok; pemetaan perlu pemeriksaan ekstra.'));
      const actions = el('div','research-intel-actions');
      const approve = el('button','button button-dark','Setujui pemetaan'); approve.type='button';
      approve.addEventListener('click',() => decideConceptMapping(item.id,'approved'));
      const reject = el('button','button','Tolak'); reject.type='button';
      reject.addEventListener('click',() => decideConceptMapping(item.id,'rejected'));
      actions.append(approve,reject); card.append(actions); suggestionRoot.append(card);
    });

    const planRoot = $('research-plans-list'); planRoot.replaceChildren();
    const plans = data.research_plans || [];
    if (!plans.length) planRoot.textContent = 'Belum ada rencana riset. Buat draft untuk melihat analisis cakupan.';
    plans.forEach(plan => {
      const card = el('article','research-intel-card');
      card.append(el('strong','',`${plan.target_date || ''} · ${plan.title}`));
      card.append(el('span','research-intel-pill',plan.status));
      card.append(el('p','',plan.focus_area || ''));
      card.append(el('p','',plan.rationale || ''));
      const candidateText = (plan.candidate_philosopher_names || (plan.candidate_philosophers || []).map(id => `ID ${id}`)).join(', ');
      if (candidateText) card.append(el('small','',`ID filsuf kandidat dari katalog aktif: ${candidateText}`));
      const conceptsText = (plan.concept_focus || []).map(item => item.name).join(' · ');
      if (conceptsText) card.append(el('small','',`Fokus konsep: ${conceptsText}`));
      const actions = el('div','research-intel-actions');
      if (plan.status === 'draft') {
        const approve = el('button','button button-dark','Setujui rencana'); approve.type='button';
        approve.addEventListener('click',() => decideResearchPlan(plan.id,'approved'));
        actions.append(approve);
      }
      if (['draft','approved'].includes(plan.status)) {
        const discover = el('button','button','Temukan sumber'); discover.type='button';
        discover.addEventListener('click',() => discoverPlanSources(plan.id));
        actions.append(discover);
      }
      card.append(actions); planRoot.append(card);
    });

    const sourceRoot = $('research-source-discoveries'); sourceRoot.replaceChildren();
    const discoveries = data.source_discoveries || [];
    if (!discoveries.length) sourceRoot.textContent = 'Belum ada lead sumber. Buat rencana, lalu jalankan penemuan sumber.';
    discoveries.forEach(item => {
      const card = el('article','research-intel-card');
      const title = el('a','research-intel-link',item.title || item.url); title.href=safeUrl(item.url); title.target='_blank'; title.rel='noopener noreferrer';
      card.append(title);
      card.append(el('small','',`${item.philosopher_name || ''} · ${item.authority_class || 'web_source'} · ${item.quality_tier || 'unassessed'} · ${item.review_status || 'pending_review'}`));
      if (item.snippet) card.append(el('p','',item.snippet));
      if (item.quality_assessment) card.append(el('small','',item.quality_assessment));
      if (item.review_status === 'pending_review') {
        const actions = el('div','research-intel-actions');
        const keep = el('button','button button-dark','Simpan sebagai lead riset'); keep.type='button';
        keep.addEventListener('click',() => decideSourceDiscovery(item.id,'retained_for_research'));
        const dismiss = el('button','button','Abaikan'); dismiss.type='button';
        dismiss.addEventListener('click',() => decideSourceDiscovery(item.id,'dismissed'));
        actions.append(keep,dismiss); card.append(actions);
      }
      sourceRoot.append(card);
    });
  }

  async function loadResearchIntelligence() {
    $('research-intelligence-message').textContent = 'Memuat peta pengetahuan dan gap riset…';
    try {
      const data = await api('/api/admin/research-intelligence?days=730');
      renderResearchIntelligence(data);
      $('research-intelligence-message').textContent = 'Analisis diperbarui. Usulan AI dan lead sumber tetap memerlukan tinjauan manusia.';
    } catch (error) { $('research-intelligence-message').textContent = error.message; }
  }

  async function decideConceptMapping(mappingId, decision) {
    try {
      await api(`/api/admin/entry-concepts/${mappingId}/decision`,{method:'POST',body:JSON.stringify({decision})});
      await loadResearchIntelligence();
    } catch(error) { $('research-intelligence-message').textContent = error.message; }
  }

  async function decideResearchPlan(planId, decision) {
    try {
      await api(`/api/admin/research-plans/${planId}/decision`,{method:'POST',body:JSON.stringify({decision})});
      await loadResearchIntelligence();
    } catch(error) { $('research-intelligence-message').textContent = error.message; }
  }

  async function discoverPlanSources(planId) {
    $('research-intelligence-message').textContent = 'Mencari dan membaca calon halaman sumber. Ini dapat menghabiskan kuota pencarian.';
    try {
      const data = await api(`/api/admin/research-plans/${planId}/discover-sources`,{method:'POST',body:'{}'});
      $('research-intelligence-message').textContent = data.message || 'Penemuan sumber selesai.';
      await loadResearchIntelligence();
    } catch(error) { $('research-intelligence-message').textContent = error.message; }
  }

  async function decideSourceDiscovery(leadId, decision) {
    try {
      await api(`/api/admin/source-discoveries/${leadId}/decision`,{method:'POST',body:JSON.stringify({decision})});
      await loadResearchIntelligence();
    } catch(error) { $('research-intelligence-message').textContent = error.message; }
  }

  $('refresh-research-intelligence').addEventListener('click',loadResearchIntelligence);
  $('extract-entry-concepts').addEventListener('click',async () => {
    $('research-intelligence-message').textContent = 'AI sedang mengusulkan peta konsep untuk maksimal lima entri…';
    try {
      const data = await api('/api/admin/research-intelligence/extract-concepts',{method:'POST',body:'{}'});
      $('research-intelligence-message').textContent = data.message || 'Ekstraksi konsep selesai.';
      await loadResearchIntelligence();
    } catch(error) { $('research-intelligence-message').textContent = error.message; }
  });
  $('generate-research-plan').addEventListener('click',async () => {
    const targetDate = $('research-plan-date').value;
    $('research-intelligence-message').textContent = 'AI sedang menilai kekosongan cakupan dan menyusun draft rencana…';
    try {
      const data = await api('/api/admin/research-plans',{method:'POST',body:JSON.stringify({target_date:targetDate || undefined})});
      $('research-intelligence-message').textContent = data.message || 'Draft rencana dibuat; periksa sebelum menyetujui.';
      await loadResearchIntelligence();
    } catch(error) { $('research-intelligence-message').textContent = error.message; }
  });

  $('save-user-settings').addEventListener('click', async () => {
    const payload = { user: {
      language: $('pref-language').value,
      reading_density: $('pref-density').value,
      reading_text_size: $('pref-text-size').value,
      notifications_enabled: $('pref-notifications').checked,
      notification_time: $('pref-notification-time').value
    }};
    try {
      if (payload.user.notifications_enabled && 'Notification' in window && Notification.permission === 'default') await Notification.requestPermission();
      await api('/api/settings',{method:'PUT',body:JSON.stringify(payload)});
      document.body.classList.toggle('density-compact', payload.user.reading_density === 'compact');
      document.body.classList.remove('reading-text-small', 'reading-text-large');
      if (payload.user.reading_text_size === 'small') document.body.classList.add('reading-text-small');
      if (payload.user.reading_text_size === 'large') document.body.classList.add('reading-text-large');
      $('user-settings-message').textContent = 'Preferensi tersimpan.';
      runReminderCheck();
    } catch(error) { $('user-settings-message').textContent = error.message; }
  });

  $('save-global-settings').addEventListener('click', async () => {
    const categories = {};
    document.querySelectorAll('[data-category]').forEach(input => { categories[input.dataset.category] = input.checked; });
    const payload = { global: { timezone: $('global-timezone').value.trim(), daily_generation_time: $('global-generation-time').value, categories } };
    try {
      await api('/api/settings',{method:'PUT',body:JSON.stringify(payload)});
      $('global-settings-message').textContent = 'Pengaturan sistem tersimpan. Jadwal worker menggunakan nilai baru secara otomatis.';
      setTimeout(() => location.reload(), 900);
    } catch(error) { $('global-settings-message').textContent = error.message; }
  });


  $('refresh-research-insights').addEventListener('click', loadResearchInsights);
  $('research-insights-window').addEventListener('change', loadResearchInsights);

  function formatBytes(value) {
    const size = Number(value || 0);
    if (size < 1024) return `${size} B`;
    if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
    return `${(size / (1024 * 1024)).toFixed(1)} MB`;
  }

  async function loadMaintenance() {
    const root = $('maintenance-health');
    if (!root) return;
    root.textContent = 'Memeriksa database dan daftar backup…';
    try {
      const data = await api('/api/admin/maintenance');
      root.replaceChildren();
      const db = data.database || {};
      const line = el('div', db.ok ? 'maintenance-ok' : 'maintenance-warning', `${db.ok ? '●' : '○'} Database ${db.ok ? 'sehat' : 'perlu diperiksa'} · ${db.dialect || 'unknown'} · ${db.check || '—'}`);
      root.append(line);
      const schedule = el('p', 'settings-note', `Backup otomatis: ${data.backup_enabled ? 'aktif' : 'nonaktif'} · ${data.backup_time || '02:30'} (${data.timezone || 'Asia/Jakarta'}) · retensi ${data.retention || 14} file.`);
      root.append(schedule);
      if (data.backup_error) root.append(el('p', 'maintenance-warning', data.backup_error));
      const list = $('maintenance-backup-list'); list.replaceChildren();
      const backups = data.backups || [];
      if (!backups.length) list.append(el('p', 'settings-note', 'Belum ada file backup. Gunakan tombol untuk membuat backup pertama.'));
      backups.forEach(item => {
        const row = el('div', 'maintenance-backup-row');
        const detail = el('div');
        detail.append(el('strong', '', item.filename));
        detail.append(el('small', '', `${formatBytes(item.size_bytes)} · ${item.kind} · ${new Date(item.created_at).toLocaleString('id-ID')}`));
        const link = el('a', 'text-link', 'Unduh');
        link.href = `/admin/backups/${encodeURIComponent(item.filename)}`;
        detail.append(link); row.append(detail); list.append(row);
      });
    } catch (error) { root.textContent = error.message; }
  }

  const maintenanceRefresh = $('refresh-maintenance');
  if (maintenanceRefresh) maintenanceRefresh.addEventListener('click', loadMaintenance);
  const backupButton = $('create-database-backup');
  if (backupButton) backupButton.addEventListener('click', async () => {
    backupButton.disabled = true; backupButton.textContent = 'Membuat backup…';
    $('maintenance-message').textContent = 'Menyalin database dan memeriksa integritas file backup.';
    try {
      const result = await api('/api/admin/maintenance/backup', {method: 'POST', body: '{}'});
      $('maintenance-message').textContent = result.message || 'Backup berhasil dibuat.';
      await loadMaintenance();
    } catch (error) { $('maintenance-message').textContent = error.message; }
    finally { backupButton.disabled = false; backupButton.textContent = 'Buat backup sekarang'; }
  });

  function renderArchiveAudit(report) {
    const root = $('archive-audit-result'); root.replaceChildren();
    const status = report.overall_status === 'source_evidence_reconfirmed' ? 'BUKTI SUMBER TERKONFIRMASI ULANG' : 'MEMERLUKAN TINJAUAN MANUSIA';
    const heading = el('div', report.overall_status === 'source_evidence_reconfirmed' ? 'audit-status audit-good' : 'audit-status audit-warn', status);
    root.append(heading);
    const entry = report.entry || {};
    root.append(el('p','audit-summary',`${entry.date || ''} · ${entry.philosopher || ''} · ${entry.content_type || ''} · status tersimpan: ${entry.verification_status || ''}`));
    const summary = report.archive_summary || {};
    root.append(el('p','audit-summary',`Struktur arsip: ${summary.total_entries || 0} entri diperiksa · ${summary.entries_with_structural_issues || 0} entri memiliki temuan struktural.`));
    if ((summary.structural_issues || []).length) {
      const list = el('ul','audit-list');
      summary.structural_issues.forEach(item => {
        const li = el('li');
        li.textContent = `${item.date} · ${item.philosopher}: ${(item.issues || []).join(' ')}`;
        list.append(li);
      });
      root.append(list);
    }
    root.append(el('h4','audit-subheading','Pemeriksaan halaman sumber entri terbaru'));
    (report.source_audit || []).forEach(source => {
      const item = el('div','audit-source');
      const link = el('a','',source.title || source.domain || source.url);
      link.href = safeUrl(source.url); link.target = '_blank'; link.rel = 'noopener noreferrer';
      item.append(link);
      item.append(el('p', source.reachable && source.evidence_excerpt_match ? 'audit-good' : 'audit-warn', source.note || 'Tidak ada catatan.'));
      item.append(el('small','',`${source.domain || ''} · ${source.authority_label || source.current_source_type || ''} · ${source.is_linked_evidence_source ? 'URL bukti tertaut' : 'konteks'} · ${source.stored_evidence_role || 'context_only'}`));
      root.append(item);
    });
    const provenance = report.provenance || {};
    root.append(el('h4','audit-subheading','Jejak bukti dan metadata'));
    root.append(el('p','audit-summary',`Sumber bukti: ${provenance.evidence_source_title || 'Belum ditetapkan'} · URL tertaut: ${provenance.evidence_source_linked ? 'Ya' : 'Tidak'}`));
    root.append(el('p','audit-summary',`Bahasa asli: ${provenance.original_language || 'Belum dipastikan'} · Bahasa teks sumber: ${provenance.source_text_language || 'Belum dipastikan'} · Penerjemah: ${provenance.translation_author || 'Belum dipastikan'} · Edisi: ${provenance.source_edition || 'Belum dipastikan'}`));
    root.append(el('p','audit-summary',`Bukti metadata cocok saat audit: ${provenance.metadata_evidence_match ? 'Ya' : 'Tidak / tidak tersedia'}`));
    const semantic = report.semantic_review || {};
    root.append(el('h4','audit-subheading','Penilaian semantik AI'));
    root.append(el('p','audit-summary',`${semantic.status || 'Belum dinilai'} · ${semantic.assessment || 'tanpa assessment'}`));
    if (semantic.notes) root.append(el('p','audit-summary',semantic.notes));
    const editorial = report.editorial_review || {};
    root.append(el('h4','audit-subheading','Status tinjauan manusia'));
    root.append(el('p','audit-summary',`${editorial.status || 'pending_human_review'}${editorial.reviewer_id ? ' · administrator #' + editorial.reviewer_id : ''}${editorial.reviewed_at ? ' · ' + editorial.reviewed_at : ''}${editorial.notes ? ' · ' + editorial.notes : ''}`));
    if (report.entry && report.entry.id) {
      $('editorial-review-entry-id').value = report.entry.id;
      $('editorial-review-entry-label').textContent = `Entri #${report.entry.id} · ${report.entry.date || ''} · ${report.entry.philosopher || ''}. Catat keputusan hanya setelah pemeriksaan sumber dilakukan.`;
      $('editorial-review-decision').value = editorial.status === 'approved' ? 'approved' : 'needs_revision';
      $('editorial-review-notes').value = '';
      $('editorial-review-message').textContent = '';
      $('editorial-review-form').classList.remove('hidden');
    }
    if ((report.warnings || []).length) {
      root.append(el('h4','audit-subheading','Catatan yang perlu ditinjau'));
      const list = el('ul','audit-list');
      report.warnings.forEach(warning => list.append(el('li','',warning)));
      root.append(list);
    }
    root.append(el('p','audit-human-note',report.translation_or_paraphrase_review || ''));
    root.append(el('p','audit-limit',report.important_limit || ''));
  }

  $('audit-latest-entry').addEventListener('click', async () => {
    const button = $('audit-latest-entry'); button.disabled = true; button.textContent = 'Memeriksa sumber…';
    $('audit-message').textContent = 'Membaca ulang halaman sumber yang tercatat. Proses dapat memerlukan waktu jika situs sumber lambat.';
    try {
      const report = await api('/api/admin/audit-archive',{method:'POST',body:'{}'});
      renderArchiveAudit(report);
      $('audit-message').textContent = 'Audit selesai. Arsip tidak diubah.';
    } catch (error) {
      $('archive-audit-result').textContent = error.message;
      $('audit-message').textContent = 'Audit tidak selesai.';
    } finally { button.disabled = false; button.textContent = 'Audit integritas arsip'; }
  });

  function renderMachiavelliVerification(result) {
    const root = $('machiavelli-source-result');
    root.replaceChildren();
    const heading = el('strong', result.verification_status === 'verified' ? 'audit-good' : 'audit-warn',
      `Status bukti sumber: ${(result.verification_status || 'unknown').toUpperCase()}`);
    root.append(heading);
    root.append(el('p','',`${result.date || ''} · ${result.philosopher || ''} · ${result.chapter_reference || ''}`));
    if (result.evidence_source_url) {
      const link = el('a','',result.evidence_source_title || 'Buka sumber primer');
      link.href = safeUrl(result.evidence_source_url); link.target = '_blank'; link.rel = 'noopener noreferrer';
      root.append(link);
    }
    const evidence = el('div','source-evidence-block');
    evidence.append(el('strong','','Bukti verbatim yang berhasil diambil'));
    evidence.append(el('blockquote','',result.evidence_excerpt || 'Tidak tersedia.'));
    root.append(evidence);
    root.append(el('p','',`Bahasa teks sumber: ${result.source_text_language || 'belum dicatat'} · Penerjemah: ${result.translation_author || 'belum dikonfirmasi'} · Edisi: ${result.source_edition || 'belum dikonfirmasi'} · Bahasa asli: ${result.original_language || 'belum dikonfirmasi'}`));
    const semantic = result.semantic_review || {};
    root.append(el('p','',`Penilaian semantik AI: ${semantic.status || 'belum tersedia'} · ${semantic.assessment || 'tanpa penilaian'}`));
    if (semantic.notes) root.append(el('p','',semantic.notes));
    root.append(el('p','audit-warn',`Status editorial tetap: ${result.editorial_review_status || 'pending_human_review'}. Persetujuan editorial tidak diubah otomatis.`));
    root.append(el('small','',result.message || ''));
  }

  $('verify-machiavelli-source').addEventListener('click', async () => {
    const button = $('verify-machiavelli-source');
    const dateValue = $('machiavelli-source-date').value || '2026-12-24';
    button.disabled = true; button.textContent = 'Membaca sumber primer…';
    $('machiavelli-source-message').textContent = 'Mengambil teks Project Gutenberg dan memeriksa Chapter XVIII. Jika sumber tidak dapat dibaca atau bukti tidak cocok, arsip tidak diubah.';
    $('machiavelli-source-result').replaceChildren();
    try {
      const result = await api('/api/admin/verify-machiavelli-source', {
        method: 'POST', body: JSON.stringify({ date: dateValue })
      });
      renderMachiavelliVerification(result);
      $('machiavelli-source-message').textContent = 'Pemeriksaan sumber selesai. Parafrasa dan status editorial tidak diubah.';
    } catch (error) {
      $('machiavelli-source-message').textContent = `Pemeriksaan tidak berhasil: ${error.message}`;
      const body = error.responseBody || {};
      const root = $('machiavelli-source-result');
      root.replaceChildren();
      (body.attempts || []).forEach(attempt => {
        const block = el('div','source-evidence-block');
        const link = el('a','',attempt.url || 'Sumber Project Gutenberg');
        link.href = safeUrl(attempt.url); link.target = '_blank'; link.rel = 'noopener noreferrer';
        block.append(link);
        block.append(el('p','',attempt.reason || 'Teks tidak cocok dengan penanda bukti.'));
        root.append(block);
      });
      const diagnostic = body.diagnostics || {};
      if (diagnostic.chapter_excerpt) {
        const block = el('div','source-evidence-block');
        block.append(el('strong','','Cuplikan diagnostik Chapter XVIII — bukan bukti terverifikasi'));
        block.append(el('p','',`Panjang teks yang dibaca: ${diagnostic.page_text_length ?? 'tidak diketahui'} karakter · Posisi Chapter XVIII: ${diagnostic.chapter_start_offset ?? 'tidak ditemukan'} · Penanda bab: ${diagnostic.chapter_marker_found ? 'Ya' : 'Tidak'} · Awal frasa: ${diagnostic.opening_marker_found ? 'Ya' : 'Tidak'} · Akhir frasa: ${diagnostic.closing_marker_found ? 'Ya' : 'Tidak'}`));
        block.append(el('blockquote','',diagnostic.chapter_excerpt));
        block.append(el('small','', 'Cuplikan ini hanya membantu pemeriksaan manual. Ia tidak disimpan sebagai bukti dan tidak mengubah status arsip.'));
        root.append(block);
      }
    } finally { button.disabled = false; button.textContent = 'Verifikasi sumber primer Machiavelli'; }
  });

  $('save-editorial-review').addEventListener('click', async () => {
    const button = $('save-editorial-review');
    const entryId = Number($('editorial-review-entry-id').value);
    const decision = $('editorial-review-decision').value;
    const notes = $('editorial-review-notes').value.trim();
    if (!entryId || notes.length < 15) {
      $('editorial-review-message').textContent = 'ID entri dan catatan minimal 15 karakter wajib diisi.';
      return;
    }
    button.disabled = true; button.textContent = 'Menyimpan…';
    try {
      const result = await api('/api/admin/editorial-review', {
        method: 'POST', body: JSON.stringify({ entry_id: entryId, decision, notes })
      });
      $('editorial-review-message').textContent = `Keputusan ${result.editorial_review_status} tersimpan.`;
    } catch (error) {
      $('editorial-review-message').textContent = error.message;
    } finally { button.disabled = false; button.textContent = 'Simpan keputusan editorial'; }
  });

  const MACHIAVELLI_APPROVED_PARAPHRASE = 'Setiap orang mengakui bahwa seorang penguasa patut dipuji apabila menepati janji, hidup dengan integritas, dan tidak menggunakan kelicikan. Namun, pengalaman menunjukkan bahwa para penguasa yang mencapai keberhasilan besar sering kali tidak terlalu mengindahkan kesetiaan pada janji. Mereka mengetahui cara mengelabui pikiran orang lain melalui kelicikan dan pada akhirnya mengalahkan mereka yang mengandalkan perkataan mereka.';
  let loadedEditorialEntry = null;
  let editorialTextWasEdited = false;

  $('editorial-revised-text').addEventListener('input', () => { editorialTextWasEdited = true; });
  $('editorial-entry-date').addEventListener('change', () => { editorialTextWasEdited = false; loadedEditorialEntry = null; });

  function renderEditorialHistory(revisions) {
    const root = $('editorial-revision-history');
    root.replaceChildren();
    if (!revisions || !revisions.length) {
      root.textContent = 'Belum ada revisi yang dicatat.';
      return;
    }
    revisions.forEach(revision => {
      const item = el('article', 'editorial-history-item');
      item.append(el('strong', '', `Revisi #${revision.id} · ${revision.decision === 'approved' ? 'Disetujui' : revision.decision}`));
      item.append(el('small', '', `${revision.created_at || ''} · ${revision.reviewer_email || 'administrator'} · keputusan sebelumnya: ${revision.previous_editorial_status || 'tidak tercatat'}`));
      item.append(el('p', '', revision.change_note || 'Tanpa catatan.'));
      const previous = el('details', 'editorial-history-details');
      const previousSummary = el('summary', '', 'Lihat versi sebelumnya');
      previous.append(previousSummary, el('blockquote', '', revision.previous_text || ''));
      const revised = el('details', 'editorial-history-details');
      revised.append(el('summary', '', 'Lihat versi yang disetujui'), el('blockquote', '', revision.revised_text || ''));
      const evidence = el('details', 'editorial-history-details');
      evidence.append(el('summary', '', 'Lihat bukti sumber saat persetujuan'), el('p', '', `${revision.evidence_source_title || ''} · ${revision.source_edition || ''}`), el('blockquote', '', revision.evidence_excerpt || ''));
      if (revision.evidence_source_url) {
        const link = el('a', '', 'Buka sumber yang digunakan');
        link.href = safeUrl(revision.evidence_source_url); link.target = '_blank'; link.rel = 'noopener noreferrer';
        evidence.append(link);
      }
      item.append(previous, revised, evidence);
      root.append(item);
    });
  }

  async function loadEditorialEntry(afterSave = false) {
    if (editorialTextWasEdited && !afterSave && !window.confirm('Muat ulang entri dan buang teks revisi yang belum disimpan?')) return;
    editorialTextWasEdited = false;
    const dateValue = $('editorial-entry-date').value || '2026-12-24';
    const button = $('load-editorial-entry');
    button.disabled = true; button.textContent = 'Memuat…';
    $('editorial-entry-message').textContent = 'Memuat teks, bukti primer, dan riwayat revisi.';
    $('editorial-entry-workspace').classList.add('hidden');
    loadedEditorialEntry = null;
    try {
      const data = await api(`/api/admin/editorial-entry?date=${encodeURIComponent(dateValue)}`);
      const entry = data.entry;
      loadedEditorialEntry = entry;
      $('editorial-entry-meta').textContent = `Entri #${entry.id} · ${entry.date} · ${entry.philosopher} · ${entry.original_work || 'Karya belum dicatat'} · ${entry.passage_reference || 'Bagian belum dicatat'} · verifikasi: ${entry.verification_status} · editorial: ${entry.editorial_review_status}`;
      $('editorial-current-text').textContent = entry.translated_text || 'Teks saat ini kosong.';
      $('editorial-source-meta').textContent = `${entry.evidence_source_title || 'Sumber bukti belum ditetapkan'} · bukti primer tertaut: ${entry.primary_evidence_linked ? 'Ya' : 'Tidak'} · bahasa asli: ${entry.original_language || 'belum dikonfirmasi'} · bahasa teks sumber: ${entry.source_text_language || 'belum dikonfirmasi'} · penerjemah: ${entry.translation_author || 'belum dikonfirmasi'} · edisi: ${entry.source_edition || 'belum dikonfirmasi'} · penilaian AI: ${entry.semantic_review_status || 'belum dinilai'} / ${entry.semantic_review_assessment || '—'}`;
      $('editorial-source-excerpt').textContent = entry.evidence_excerpt || 'Belum ada excerpt bukti yang tersimpan.';
      const sourceLink = $('editorial-source-link');
      if (entry.evidence_source_url && safeUrl(entry.evidence_source_url) !== '#') {
        sourceLink.href = safeUrl(entry.evidence_source_url); sourceLink.classList.remove('hidden');
      } else {
        sourceLink.removeAttribute('href'); sourceLink.classList.add('hidden');
      }
      {
        const hasPriorApprovedRevision = (data.revisions || []).some(revision => revision.decision === 'approved' && revision.revised_text === entry.translated_text);
        const isMachChapter = entry.philosopher.toLowerCase().includes('machiavelli') &&
          entry.original_work.toLowerCase().includes('the prince') &&
          /xviii|18/i.test(entry.passage_reference || '') && entry.date === '2026-12-24';
        $('editorial-revised-text').value = (isMachChapter && !hasPriorApprovedRevision)
          ? MACHIAVELLI_APPROVED_PARAPHRASE : (entry.translated_text || '');
        editorialTextWasEdited = false;
      }
      $('editorial-revision-save-message').textContent = '';
      renderEditorialHistory(data.revisions || []);
      $('editorial-entry-workspace').classList.remove('hidden');
      $('editorial-entry-message').textContent = entry.verification_status === 'verified' && entry.primary_evidence_linked
        ? 'Entri dan bukti primer berhasil dimuat. Periksa teks revisi sebelum menyimpan.'
        : 'Peringatan: bukti primer belum terhubung atau belum berstatus Verified. Penyimpanan revisi akan ditolak sampai bukti memenuhi syarat.';
    } catch (error) {
      $('editorial-entry-message').textContent = error.message;
    } finally { button.disabled = false; button.textContent = 'Muat entri untuk revisi'; }
  }

  $('load-editorial-entry').addEventListener('click', () => loadEditorialEntry(false));

  $('save-editorial-revision').addEventListener('click', async () => {
    if (!loadedEditorialEntry) {
      $('editorial-revision-save-message').textContent = 'Muat entri terlebih dahulu.';
      return;
    }
    const revisedText = $('editorial-revised-text').value.trim();
    const notes = $('editorial-revision-notes').value.trim();
    if (revisedText.length < 50 || notes.length < 20) {
      $('editorial-revision-save-message').textContent = 'Parafrasa minimal 50 karakter dan catatan keputusan minimal 20 karakter.';
      return;
    }
    const confirmed = window.confirm('Simpan parafrasa ini sebagai teks aktif untuk pembaca, catat persetujuan editorial manusia, dan simpan versi sebelumnya dalam riwayat?');
    if (!confirmed) return;
    const button = $('save-editorial-revision');
    button.disabled = true; button.textContent = 'Menyimpan revisi…';
    try {
      const result = await api('/api/admin/editorial-entry/revise', {
        method: 'POST',
        body: JSON.stringify({
          entry_id: loadedEditorialEntry.id,
          expected_previous_text: loadedEditorialEntry.translated_text,
          revised_text: revisedText,
          notes
        })
      });
      await loadEditorialEntry(true);
      $('editorial-revision-save-message').textContent = result.message || 'Revisi dan persetujuan berhasil disimpan.';
    } catch (error) {
      $('editorial-revision-save-message').textContent = error.message;
    } finally { button.disabled = false; button.textContent = 'Simpan revisi dan catat persetujuan saya'; }
  });

  $('generate-now').addEventListener('click', async () => {
    const button = $('generate-now'); button.disabled = true; button.textContent = 'Sedang meneliti…';
    $('generation-message').textContent = 'Penelusuran sumber primer dan sekunder sedang berjalan.';
    try {
      const result = await api('/api/admin/generate',{method:'POST',body:'{}'});
      $('generation-message').textContent = result.already_exists ? 'Tanggal ini sudah memiliki satu entri; tidak ada duplikasi.' : 'Satu entri berhasil diterbitkan.';
      await loadLogs();
    } catch(error) {
      $('generation-message').textContent = `Tidak diterbitkan: ${error.message}`;
      await loadLogs();
    } finally { button.disabled = false; button.textContent = 'Riset & terbitkan hari ini'; }
  });

  function runReminderCheck() {
    if (!settings || !settings.user.notifications_enabled || !('Notification' in window) || Notification.permission !== 'granted') return;
    const now = new Date();
    const [hour, minute] = (settings.user.notification_time || '08:00').split(':').map(Number);
    const key = `tdp-reminder-${now.toISOString().slice(0,10)}`;
    if (now.getHours() === hour && now.getMinutes() === minute && !sessionStorage.getItem(key)) {
      new Notification('The Daily Philosopher', { body: 'Satu penemuan filosofis menanti Anda.', tag: 'daily-philosopher' });
      sessionStorage.setItem(key,'sent');
    }
  }
  setInterval(runReminderCheck, 30000);
  load();
})();
