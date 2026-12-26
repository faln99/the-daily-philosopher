(() => {
  const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
  async function api(url, options = {}) {
    const headers = Object.assign({ 'Accept': 'application/json' }, options.headers || {});
    if (options.body && !headers['Content-Type']) headers['Content-Type'] = 'application/json';
    if (['POST', 'PUT', 'PATCH', 'DELETE'].includes((options.method || 'GET').toUpperCase())) headers['X-CSRFToken'] = token;
    const response = await fetch(url, Object.assign({ credentials: 'same-origin' }, options, { headers }));
    let body;
    try { body = await response.json(); } catch (_) { body = {}; }
    if (!response.ok) {
      const error = new Error(body.error || `Permintaan gagal (${response.status}).`);
      error.responseBody = body;
      error.status = response.status;
      throw error;
    }
    return body;
  }
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }
  function formatDate(value, locale = 'id-ID', timeZone = 'Asia/Jakarta') {
    if (!value) return '—';
    const date = new Date(`${value}T12:00:00`);
    return new Intl.DateTimeFormat(locale, { day: 'numeric', month: 'long', year: 'numeric', timeZone }).format(date);
  }
  function safeUrl(value) {
    try { const u = new URL(value); return ['http:', 'https:'].includes(u.protocol) ? u.href : '#'; }
    catch (_) { return '#'; }
  }
  function sourceList(list, target) {
    target.replaceChildren();
    (list || []).forEach(source => {
      const li = el('li');
      const a = el('a', '', source.title || source.domain || 'Sumber');
      a.href = safeUrl(source.url); a.target = '_blank'; a.rel = 'noopener noreferrer';
      li.append(a);
      const kind = el('span', 'source-kind', source.authority_label || (
        source.source_type === 'primary_text_repository' ? 'REPOSITORI TEKS PRIMER' :
        ['academic_secondary','academic_university_publication'].includes(source.source_type) ? 'REFERENSI AKADEMIS SEKUNDER' :
        source.source_type === 'university_repository_unassessed' ? 'REPOSITORI UNIVERSITAS · BELUM DINILAI' :
        'SUMBER PENDUKUNG'
      ));
      li.append(kind);
      target.append(li);
    });
  }
  window.TDP = { api, el, formatDate, safeUrl, sourceList, viewerIsAdmin: false };
})();

// Load user preferences once per page; reuse the same response for reminders.
(async () => {
  let settings;
  try {
    settings = await window.TDP.api('/api/settings');
    document.body.classList.toggle('density-compact', settings.user.reading_density === 'compact');
    document.body.classList.remove('reading-text-small', 'reading-text-large');
    if (settings.user.reading_text_size === 'small') document.body.classList.add('reading-text-small');
    if (settings.user.reading_text_size === 'large') document.body.classList.add('reading-text-large');
  } catch (_) {
    return; // Not signed in or preferences are temporarily unavailable.
  }

  // Browser reminder is client-side and only runs while an authenticated page stays open.
  if (!('Notification' in window) || Notification.permission !== 'granted') return;
  try {
    if (!settings.user.notifications_enabled) return;
    const timeZone = settings.global.timezone || 'Asia/Jakarta';
    const [targetHour, targetMinute] = (settings.user.notification_time || '08:00').split(':').map(Number);
    const check = () => {
      const now = new Date();
      const parts = new Intl.DateTimeFormat('en-GB', { timeZone, hour: '2-digit', minute: '2-digit', year: 'numeric', month: '2-digit', day: '2-digit', hourCycle: 'h23' }).formatToParts(now);
      const values = Object.fromEntries(parts.map(p => [p.type, p.value]));
      const key = `tdp-reminder-${values.year}-${values.month}-${values.day}`;
      if (Number(values.hour) === targetHour && Number(values.minute) === targetMinute && !sessionStorage.getItem(key)) {
        new Notification('The Daily Philosopher', { body: 'Satu penemuan filosofis menanti Anda.', tag: 'daily-philosopher' });
        sessionStorage.setItem(key, 'sent');
      }
    };
    check();
    setInterval(check, 30000);
  } catch (_) { /* Time zone or notification support is unavailable. */ }
})();
