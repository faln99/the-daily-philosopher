## 0.4.0 — Research Intelligence & Autonomous Curation

- Tambah Knowledge Map dengan node konsep dan pemetaan konsep-ke-entri yang diusulkan AI; semua mapping menunggu tinjauan administrator.
- Tambah provenance graph konsep → entri → filsuf; edge menjelaskan asosiasi dokumenter, bukan persetujuan atau pengaruh filosofis.
- Tambah Coverage Gap Analysis untuk menemukan filsuf, kategori aktif, dan konsep yang belum terwakili dalam arsip yang terlihat pembaca.
- Tambah AI Research Planning: draft tanggal-spesifik berdasarkan gap coverage dan katalog aktif. ID kandidat divalidasi terhadap katalog nyata; administrator harus menyetujui rencana.
- Rencana yang disetujui memprioritaskan filsuf kandidat dan kueri sumber untuk tanggal target yang sama tanpa mengubah verifikasi atau standar bukti.
- Tambah Source Discovery berbasis Tavily untuk menyimpan lead sumber dengan klasifikasi otoritas/tier. Lead bukan bukti; hanya lead yang dipertahankan administrator digunakan sebagai tambahan bahan pencarian dan tetap harus dibaca serta diverifikasi ulang.
- Tambah editorial analytics status untuk mengawasi sebaran keputusan editorial, status verifikasi, dan assessment semantik.
- Perluas perbandingan kebaruan konseptual dengan memasukkan label konsep terdahulu yang telah disetujui; label tersebut hanya indeks advisory.
- Tambah tabel `philosophical_concept`, `entry_concept`, `research_plan`, dan `source_discovery_lead`; migrasi menggunakan `db.create_all()` dan tidak mengubah tabel/arsip lama.
- Tambah helper tests untuk slug konsep, validasi kandidat plan terhadap katalog, coverage report, provenance graph, dan validasi anchor konsep. Graph dibatasi untuk UI dan tidak mengembalikan edge yang menunjuk ke node yang terpotong.
- Tambah pemeriksaan defensif untuk data JSON rencana lama/invalid agar kueri atau ID yang malformed dilewati, bukan menggagalkan siklus riset.
- Source Discovery dibatasi maksimal enam kueri Tavily dan tiga URL hasil per kueri; tiap lead dibaca langsung secara aman dan tetap dicatat sebagai lead, bukan bukti.

## 0.3.0 — Research Quality & Diversity Engine



- Added **Source Intelligence** tiers for directly read primary texts, scholarly secondary publications, university repositories not yet assessed, and supporting web material. The tier is explicitly a research-priority heuristic, never a verification status.
- Search-source gathering now ranks candidate pages by authority classification and direct-read quality; exact excerpt matching remains a separate check tied to the selected URL.
- Added **Philosophical Diversity** balancing across category, tradition family, and philosopher recency. A configurable cooldown reduces rapid repeat appearances; diversity only orders candidates and cannot bypass source/semantic verification.
- Added `tradition_family` for scheduling groups, with conservative inference from catalog tradition labels. Existing explicit groupings are preserved; legacy/default values are backfilled for discovered and seeded philosophers.
- Added **Research Memory** as a private administrator-only record of published, duplicate, insufficient-evidence, semantic-rejected, and failed candidates. It stores candidate text/topic, philosopher/tradition, sources/quality report, decision reason, and duplicate references.
- Candidate prompts now include recent publications and research memory to discourage recycling unsupported or substantially repeated propositions.
- Added text/embedding duplicate checks against previously detected duplicate candidates, plus an AI advisory conceptual comparison against published ideas and prior semantic duplicates. Shared themes alone do not trigger rejection; only a specific matched proposition with medium/high confidence can be rejected as a conceptual duplicate.
- Added admin-only **Research Quality & Diversity** insights showing publication diversity, source tiers, candidate outcomes, and recent research memory.
- Updated the dedicated Machiavelli Gutenberg verification route so its directly read matching primary excerpt is also recorded in Source Intelligence with a `primary_text_with_matching_excerpt` tier. This tier remains distinct from verification and editorial approval.
- Added additive migration for source-quality columns, philosopher tradition families, and the new `research_candidate_memory` table. Existing content, users, bookmarks, preferences, and editorial revision history are preserved.
- Added regression tests for diversity ranking, tradition grouping, source quality vs verification distinction, admin insights access, and the Machiavelli source-quality record.

# Changelog

## 0.2.9 — Human-approved editorial revision ledger

- Added an immutable editorial revision ledger that snapshots the previous and revised paraphrase, previous editorial decision/notes/reviewer, new decision, reviewer, timestamp, source URL, verbatim evidence, original/source languages, translator, edition metadata, and AI semantic assessment at the time of review.
- Added an administrator-only workspace to load an archived paraphrase, inspect its currently linked primary evidence, apply a revised text, and record explicit human approval.
- The Machiavelli entry dated 2026-12-24 is prefilled with the exact paraphrase approved by the user in the project conversation; it is not written to the database until the administrator saves it.
- Revision saving requires `verification_status=verified`, a stored evidence excerpt, and a matching linked `primary_evidence` source record classified as `primary_text_repository`.
- Added optimistic concurrency validation so a stale editor cannot overwrite a newer text.
- Reader visibility uses the revised text after approval; the previous wording remains available only in administrator revision history.
- The AI semantic assessment for the old wording is snapshotted in the revision ledger and marked stale for the new wording; it is not reused or promoted to a human assessment. Original language remains unconfirmed unless independently evidenced.
- Added regression tests for successful revision, immutable history, source-evidence requirements, stale edits, and reader access restrictions.
- Database migration is additive: `db.create_all()` creates the new `editorial_revision` table; existing entry rows and content are not rewritten.


## 0.2.8
- Fixed the Machiavelli primary-source check: the Gutenberg book text can now be read up to 500,000 characters for this narrowly scoped check, avoiding truncation before Chapter XVIII.
- The verifier skips repeated Chapter XVIII headings in the contents page and accepts only a chapter-body section containing both opening/closing evidence markers.
- Verbatim matching now tolerates source line wrapping and whitespace normalization while preserving the exact source slice as evidence; no fuzzy word substitutions are allowed.
- Failure diagnostics now include fetched text length and chapter offsets, and expose a larger chapter excerpt for manual inspection.
- The Indonesian paraphrase and editorial review state remain unchanged by the source check.

# Changelog

## 0.2.6 — Machiavelli primary-source verification

- Added an administrator-only, date-targeted verification action for the existing Niccolò Machiavelli paraphrase attributed to *The Prince*, Chapter XVIII.
- The action fetches only the fixed Project Gutenberg eBook #1232 HTML URL; it is not a user-supplied URL fetcher.
- It checks the title/author markers, Chapter XVIII boundary, and verbatim passage opening/closing markers before changing any record. A failed fetch or mismatch leaves the archive unchanged.
- On success, the exact retrieved evidence is attached to the specific Gutenberg URL, classified as a primary-text repository, and linked as the entry's evidence source. The former Bard repository record is retained as context only.
- The source check may mark the source evidence `verified`, but it never rewrites the paraphrase or approves the editorial review. The original language (Italian) remains unasserted unless separately supported by source metadata.
- Adds an advisory AI semantic review when an AI provider is configured; it remains separate from human editorial approval.
- Archive audit now reports missing original language, source language, translator, edition, and metadata evidence separately.
- No database schema change.

## 0.2.5 — Admin archive visibility and review workflow

- Fixed the archive visibility mismatch: administrators can now see all stored entries regardless of verification/editorial state, including `unverified`, `needs_revision`, and `rejected`, so records remain reviewable instead of appearing lost.
- Regular readers continue to have entries marked `needs_revision` or `rejected` withheld.
- Added administrator-only verification/editorial status filters and visible verification/review labels in archive cards.
- Aligned daily entry, published-date navigation, philosopher detail entries, and bookmarks with the administrator/reader visibility distinction.
- Added regression tests for admin vs reader visibility, opening withheld daily entries, and editorial-status filtering.
- No database schema changes; existing archive records and user data are preserved.


## 0.2.4 — Source provenance, evidence traceability, contextual review

- Tambah klasifikasi otoritas sumber yang konservatif; dokumen di repositori universitas tidak otomatis dianggap publikasi akademis.
- Simpan URL sumber bukti yang spesifik, excerpt verbatim, metadata edisi/bahasa hanya bila didukung excerpt metadata yang cocok langsung.
- Tambah penilaian kesetiaan semantik berbantuan AI yang bersifat advisory; tidak pernah menggantikan persetujuan manusia. Kandidat yang dinilai unsupported ditolak.
- Tambah status tinjauan editorial manusia, catatan, waktu, dan identitas administrator. Keputusan `needs_revision`/`rejected` menyembunyikan entri dari pembaca tanpa menghapus arsip.
- Tingkatkan audit untuk memeriksa sumber bukti tertaut terlebih dahulu, klasifikasi sumber terkini, bukti metadata, dan status tinjauan.
- Migrasi database bersifat aditif; entri lama ditandai belum dinilai tanpa mengubah teks atau status verifikasinya.

## 0.2.3 — 2026-12-24
- Verifikasi publikasi kini hanya memakai excerpt yang cocok pada teks halaman yang berhasil diambil langsung dari URL sumber; search snippets/Tavily extracts hanya menjadi konteks riset, bukan bukti Verified.
- Klasifikasi domain primer diperketat: domain hosting umum dan kompilasi sumber tidak otomatis dipercaya sebagai repositori primer.
- Catatan sumber arsip menjelaskan apakah teks halaman benar-benar diambil langsung.
- Ditambahkan audit arsip baca-saja untuk pemeriksaan struktur semua entri dan pembacaan ulang URL sumber entri terbaru dari Pengaturan administrator.
- Audit memeriksa keterjangkauan sumber, kecocokan excerpt, kecocokan kutipan asli, metadata karya/bagian, serta menampilkan catatan bahwa kesetiaan terjemahan/parafrasa tetap memerlukan telaah manusia.
- UI membedakan kutipan langsung dan parafrasa serta menyatakan bahwa terjemahan/parafrasa AI belum ditinjau independen oleh manusia.
- Database dan skema tidak berubah; arsip lama tidak dimutasi oleh audit.


## 0.2.2 — 2026-12-24
- Fixed logout for remembered sessions: preserve Flask-Login's remember-cookie clearing marker instead of clearing the entire session.
- Added a regression test ensuring a logged-out user is redirected to the sign-in page on the next protected request.

## v0.2.1 — Reliability improvements for AI research

- Added bounded retry with exponential backoff for temporary provider errors (HTTP 408, 425, 429, 500, 502, 503, 504); honors numeric Retry-After values.
- Marked exhausted temporary provider failures separately so a daily run stops instead of retrying the same outage for multiple philosophers.
- Improved Gemini JSON parsing for code fences, short preambles, and safely recognizable philosopher arrays.
- Added one conservative paraphrase fallback when a proposed direct quote does not match the fetched primary text verbatim. The replacement still requires a verbatim supporting excerpt from a primary or credible academic source.
- Kept fail-closed behavior: unsupported paraphrases and unverifiable citations are not published.
- Updated the Gemini example model to the model ID returned as the replacement in the user's API error; verify availability in Google AI Studio.
- Added `AI_REQUEST_RETRIES` configuration (default 3).

## v0.2.0

- Initial Multi-Provider AI support for Gemini, Groq, and OpenRouter.


## 0.2.7 — Machiavelli source diagnostics and text-format fallback

- Prefer the Project Gutenberg #1232 plain-text file and retain the fixed historical HTML URL as a fallback.
- Preserve plain-text source content without passing it through an HTML parser.
- Keep the exact Chapter XVIII passage requirements unchanged; no fuzzy match or AI-generated evidence is accepted.
- When a marker fails, return a limited Chapter XVIII diagnostic excerpt for administrator inspection. The excerpt is explicitly non-evidentiary and is never saved or used to change verification status.
- Show all fixed source URLs attempted and why each failed; failed checks remain read-only.
- Preserve paraphrase, editorial decision, old sources, and database data when evidence does not match.

## v0.5.0 — Philosophical Knowledge Library & Comparative Intelligence

- Added a dedicated Philosophy Library page separate from the daily publication experience.
- Added a public, human-curated view of source-backed intellectual relations and timeline events.
- Added user-initiated comparisons across 2–4 active philosophers. Historical facts and comparison claims without valid source references are removed; interpretive readings remain explicitly separate and private to their owner.
- Added user-initiated original-work exploration. Search results remain private research leads and are never promoted to verified source evidence automatically.
- Added private personal knowledge collections with access checks for every item type.
- Added administrator workflows to submit and review intellectual relations and timeline events. Approval requires a directly readable source, exact excerpt matching, an eligible primary/academic source classification, and approved/active related entities.
- Preserved existing daily publication, verification, Research Intelligence, and editorial revision workflows.


## v0.6.0 — Reliability, Security & User Experience

- Added admin-only database health inspection, manual backup/download, daily scheduler backups, retention, SQLite offline recovery tools, and PostgreSQL `pg_dump` validation.
- Added hashed login throttling, bounded session and remember-cookie lifetimes, CSP and additional security headers.
- Added global search across visible entries, active philosophers, approved concepts, and visible-entry sources.
- Added reading text-size preferences applied across pages, skip link, print styles, mobile navigation refinements.
- Added database lookup indexes and batched archive bookmark lookup to reduce N+1 queries.
- Preserved existing editorial and research verification gates.
