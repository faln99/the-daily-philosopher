import json
import re

from .extensions import db
from .models import Category, Philosopher
from .research_quality import infer_tradition_family


CATEGORIES = [
    ("greek_roman", "Yunani Kuno dan Romawi", "Kuno", True, 10,
     "Filsafat Yunani dan Romawi dari periode klasik hingga akhir zaman kuno."),
    ("islamic", "Filsafat dan Pemikiran Islam", "Abad Pertengahan dan tradisi Islam", True, 20,
     "Tradisi falsafah, kalam, tasawuf, politik, dan historiografi dalam peradaban Islam."),
    ("eastern", "Filsafat Timur", "Tradisi Asia Timur", True, 30,
     "Pemikiran Tiongkok, Jepang, dan tradisi Asia Timur lainnya."),
    ("medieval", "Filsafat Abad Pertengahan", "Abad Pertengahan", True, 40,
     "Pemikiran filosofis dan teologis Eropa abad pertengahan."),
    ("early_modern", "Filsafat Modern Awal", "Modern awal", True, 50,
     "Perkembangan filsafat Eropa sejak Renaisans hingga Pencerahan."),
    ("modern_contemporary", "Filsafat Modern dan Kontemporer", "Modern dan kontemporer", False, 60,
     "Kategori ini nonaktif secara bawaan dan dapat diaktifkan melalui Pengaturan."),
]

# Katalog awal adalah metadata direktori, bukan konten harian atau kutipan.
PHILOSOPHERS = [
    ("socrates", "Socrates", [], "Yunani Kuno", "Filsafat Yunani; etika dan metode dialog", "Filsuf Athena yang dikenal melalui metode tanya-jawab elenktik. Tidak ada karya tertulis yang secara meyakinkan berasal langsung darinya; gagasannya terutama dikenal melalui penulis lain.", ["Dialog-dialog Plato", "Memorabilia (Xenophon)"], "greek_roman"),
    ("plato", "Plato", [], "Yunani Kuno", "Platonisme", "Filsuf Athena dan pendiri Akademi. Dialog-dialognya membahas pengetahuan, keadilan, jiwa, politik, dan bentuk-bentuk realitas.", ["Republic", "Apology", "Phaedo", "Symposium", "Theaetetus"], "greek_roman"),
    ("aristotle", "Aristotle", [], "Yunani Kuno", "Aristotelianisme; logika, metafisika, etika", "Filsuf Yunani yang menulis tentang logika, alam, metafisika, politik, retorika, dan etika; karyanya berpengaruh luas pada tradisi filsafat berikutnya.", ["Nicomachean Ethics", "Politics", "Metaphysics", "Poetics", "De Anima"], "greek_roman"),
    ("epicurus", "Epicurus", [], "Yunani Kuno", "Epikureanisme", "Filsuf Athena yang mengembangkan filsafat tentang kesenangan, ketenangan, persahabatan, dan pemahaman alam.", ["Letter to Menoeceus", "Principal Doctrines", "Letter to Herodotus"], "greek_roman"),
    ("zeno-of-citium", "Zeno dari Citium", [], "Yunani Kuno", "Stoa awal", "Filsuf dari Citium yang mendirikan tradisi Stoa di Athena. Karya-karyanya tidak bertahan utuh dan dikenal melalui kesaksian penulis kemudian.", ["Republic (hilang)", "Fragmen dan kesaksian kuno"], "greek_roman"),
    ("seneca", "Seneca", ["Lucius Annaeus Seneca"], "Romawi Kuno", "Stoisisme Romawi", "Filsuf Stoa, penulis tragedi, dan negarawan Romawi. Surat dan esainya membahas etika, waktu, kemarahan, serta kehidupan manusia.", ["Letters to Lucilius", "On the Shortness of Life", "On Anger", "On Benefits"], "greek_roman"),
    ("epictetus", "Epictetus", [], "Romawi Kuno", "Stoisisme", "Filsuf Stoa yang mengajar di Nicopolis. Ajarannya terutama dilestarikan oleh muridnya, Arrian, dalam Discourses dan Enchiridion.", ["Discourses", "Enchiridion"], "greek_roman"),
    ("marcus-aurelius", "Marcus Aurelius", [], "Romawi Kuno", "Stoisisme Romawi", "Kaisar Romawi dan penulis catatan filosofis pribadi yang dikenal sebagai Meditations.", ["Meditations"], "greek_roman"),
    ("cicero", "Cicero", ["Marcus Tullius Cicero"], "Romawi Kuno", "Filsafat Romawi; akademisme dan Stoisisme", "Negarawan, orator, dan penulis Romawi yang memperkenalkan serta mengolah banyak perdebatan filsafat Yunani dalam bahasa Latin.", ["On Duties", "Tusculan Disputations", "On the Nature of the Gods", "De Republica"], "greek_roman"),
    ("plotinus", "Plotinus", [], "Kuno Akhir", "Neoplatonisme", "Filsuf utama Neoplatonisme yang mengembangkan pemikiran tentang Yang Esa, Nous, dan Jiwa.", ["Enneads"], "greek_roman"),
    ("al-farabi", "Al-Farabi", ["Abu Nasr al-Farabi"], "Abad Pertengahan", "Falsafah Islam; Neoplatonisme dan Aristotelianisme", "Filsuf dalam tradisi Islam yang menulis tentang logika, metafisika, politik, musik, dan hubungan filsafat dengan agama.", ["Al-Madina al-Fadila", "Ihsa al-Ulum", "Kitab al-Huruf"], "islamic"),
    ("ibn-sina", "Ibn Sina", ["Avicenna", "Abu Ali al-Husayn ibn Sina"], "Abad Pertengahan", "Falsafah Islam; Avicennisme", "Filsuf dan dokter yang menyusun sistem metafisika serta filsafat alam berpengaruh dalam tradisi Islam dan Latin.", ["The Book of Healing ( al-Shifa )", "The Canon of Medicine", "The Book of Salvation"], "islamic"),
    ("al-ghazali", "Al-Ghazali", ["Abu Hamid al-Ghazali"], "Abad Pertengahan", "Teologi Islam; tasawuf dan kritik falsafah", "Teolog, ahli hukum, dan pemikir sufi yang membahas kepastian pengetahuan, etika, spiritualitas, serta kritik terhadap sejumlah tesis para filsuf.", ["The Incoherence of the Philosophers", "Deliverance from Error", "Ihya Ulum al-Din"], "islamic"),
    ("ibn-rushd", "Ibn Rushd", ["Averroes", "Abu al-Walid ibn Rushd"], "Abad Pertengahan", "Falsafah Islam; Aristotelianisme", "Filsuf, hakim, dan dokter Andalusia yang menulis komentar atas Aristoteles serta membahas hubungan demonstrasi filosofis dan wahyu.", ["The Decisive Treatise", "Incoherence of the Incoherence", "Commentaries on Aristotle"], "islamic"),
    ("ibn-khaldun", "Ibn Khaldun", [], "Abad Pertengahan", "Filsafat sejarah dan ilmu peradaban", "Sejarawan dan pemikir sosial dari Afrika Utara yang menganalisis masyarakat, kekuasaan, solidaritas kelompok, dan perubahan dinasti.", ["Al-Muqaddimah", "Kitab al-Ibar"], "islamic"),
    ("ibn-arabi", "Ibn Arabi", ["Muhyiddin Ibn Arabi"], "Abad Pertengahan", "Tasawuf filosofis", "Pemikir sufi Andalusia yang menulis tentang wujud, pengetahuan, imajinasi, dan hubungan manusia dengan realitas ilahi.", ["The Meccan Revelations", "The Bezels of Wisdom"], "islamic"),
    ("confucius", "Confucius", ["Kongzi", "Kong Fuzi"], "Tiongkok Kuno", "Konfusianisme", "Pemikir Tiongkok yang ajarannya menekankan pembentukan karakter, relasi sosial, ritual, kebajikan, dan tata pemerintahan.", ["Analects (Lunyu)"], "eastern"),
    ("laozi", "Laozi", ["Lao Tzu"], "Tiongkok Kuno", "Daoisme", "Tokoh yang secara tradisional dikaitkan dengan Dao De Jing. Identitas historis dan kepengarangan teks tersebut masih menjadi bahan kajian.", ["Dao De Jing (Tao Te Ching)"], "eastern"),
    ("zhuangzi", "Zhuangzi", ["Chuang Tzu"], "Tiongkok Kuno", "Daoisme", "Pemikir yang namanya dikaitkan dengan kumpulan teks Daois yang menggunakan cerita, dialog, dan paradoks untuk menyelidiki pengetahuan dan kehidupan.", ["Zhuangzi"], "eastern"),
    ("mencius", "Mencius", ["Mengzi"], "Tiongkok Kuno", "Konfusianisme", "Filsuf Konfusian yang membahas sifat manusia, kebajikan, pendidikan moral, dan legitimasi pemerintahan.", ["Mencius"], "eastern"),
    ("sun-tzu", "Sun Tzu", ["Sunzi"], "Tiongkok Kuno", "Pemikiran strategi militer", "Nama tradisional yang dikaitkan dengan The Art of War. Penanggalan dan sejarah penyusunan teks menjadi bahan perdebatan akademis.", ["The Art of War (Sunzi Bingfa)"], "eastern"),
    ("miyamoto-musashi", "Miyamoto Musashi", [], "Jepang awal modern", "Pemikiran strategi dan seni bela diri", "Pendekar dan penulis Jepang yang dikenal melalui risalah strategi serta refleksi tentang praktik dan penguasaan keterampilan.", ["The Book of Five Rings (Go Rin no Sho)"], "eastern"),
    ("augustine", "Augustine dari Hippo", ["Augustinus"], "Abad Pertengahan awal", "Filsafat Kristen; Neoplatonisme", "Uskup dan penulis Kristen yang membahas waktu, ingatan, kehendak, kejahatan, dan hubungan iman dengan pengetahuan.", ["Confessions", "The City of God", "On Free Choice of the Will"], "medieval"),
    ("boethius", "Boethius", ["Anicius Manlius Severinus Boethius"], "Abad Pertengahan awal", "Filsafat Latin; Neoplatonisme", "Penulis dan negarawan Romawi akhir yang meneruskan perdebatan filsafat Yunani dalam tradisi Latin.", ["The Consolation of Philosophy"], "medieval"),
    ("thomas-aquinas", "Thomas Aquinas", [], "Abad Pertengahan", "Skolastisisme; Aristotelianisme Kristen", "Teolog dan filsuf skolastik yang mengembangkan sintesis pemikiran Aristoteles dan teologi Kristen.", ["Summa Theologiae", "Summa contra Gentiles", "On Being and Essence"], "medieval"),
    ("machiavelli", "Niccolò Machiavelli", [], "Renaisans", "Filsafat politik; republikanisme", "Pemikir politik Firenze yang menelaah kekuasaan, pendirian negara, konflik politik, dan republik melalui analisis historis.", ["The Prince", "Discourses on Livy", "The Art of War"], "early_modern"),
    ("descartes", "René Descartes", [], "Modern awal", "Rasionalisme", "Filsuf dan matematikawan Prancis yang mengembangkan metode keraguan, teori pikiran, dan filsafat alam mekanistik.", ["Meditations on First Philosophy", "Discourse on the Method", "Principles of Philosophy"], "early_modern"),
    ("spinoza", "Baruch Spinoza", [], "Modern awal", "Rasionalisme; monisme", "Filsuf Belanda yang mengembangkan metafisika substansi tunggal, teori afek, dan etika geometris.", ["Ethics", "Theological-Political Treatise", "Political Treatise"], "early_modern"),
    ("locke", "John Locke", [], "Modern awal", "Empirisme; liberalisme politik", "Filsuf Inggris yang menulis tentang pengalaman, identitas personal, pengetahuan, toleransi, dan pemerintahan.", ["An Essay Concerning Human Understanding", "Two Treatises of Government", "A Letter Concerning Toleration"], "early_modern"),
    ("hume", "David Hume", [], "Pencerahan Skotlandia", "Empirisme; skeptisisme", "Filsuf Skotlandia yang menelaah pengalaman, sebab-akibat, identitas diri, moralitas, dan batas pengetahuan.", ["A Treatise of Human Nature", "An Enquiry Concerning Human Understanding", "An Enquiry Concerning the Principles of Morals"], "early_modern"),
    ("nietzsche", "Friedrich Nietzsche", [], "Modern", "Filsafat kontinental; kritik moralitas", "Filsuf Jerman yang mengkritik moralitas, agama, dan metafisika serta mengembangkan gagasan tentang nilai dan pembentukan diri.", ["Thus Spoke Zarathustra", "Beyond Good and Evil", "On the Genealogy of Morality"], "modern_contemporary"),
    ("schopenhauer", "Arthur Schopenhauer", [], "Modern", "Pesimisme filosofis; idealisme", "Filsuf Jerman yang menempatkan kehendak sebagai konsep sentral dalam metafisika dan membahas penderitaan serta seni.", ["The World as Will and Representation", "On the Basis of Morality"], "modern_contemporary"),
    ("kierkegaard", "Søren Kierkegaard", [], "Modern", "Eksistensialisme awal; filsafat agama", "Pemikir Denmark yang menulis tentang subjektivitas, pilihan, kecemasan, iman, dan kehidupan individual.", ["Either/Or", "Fear and Trembling", "The Sickness Unto Death"], "modern_contemporary"),
    ("sartre", "Jean-Paul Sartre", [], "Kontemporer", "Eksistensialisme; fenomenologi", "Filsuf dan penulis Prancis yang membahas kebebasan, tanggung jawab, kesadaran, dan keberadaan manusia.", ["Being and Nothingness", "Existentialism Is a Humanism", "Critique of Dialectical Reason"], "modern_contemporary"),
    ("camus", "Albert Camus", [], "Kontemporer", "Filsafat absurditas; humanisme", "Penulis dan pemikir Prancis-Aljazair yang mengeksplorasi absurditas, pemberontakan, dan solidaritas manusia.", ["The Myth of Sisyphus", "The Rebel", "The Plague"], "modern_contemporary"),
    ("arendt", "Hannah Arendt", [], "Kontemporer", "Filsafat politik", "Pemikir politik yang menganalisis totalitarianisme, tindakan, ruang publik, kekuasaan, dan tanggung jawab.", ["The Origins of Totalitarianism", "The Human Condition", "Eichmann in Jerusalem"], "modern_contemporary"),
    ("foucault", "Michel Foucault", [], "Kontemporer", "Filsafat kontinental; genealogi dan teori sosial", "Filsuf Prancis yang meneliti hubungan pengetahuan dan kekuasaan, praktik disipliner, institusi, dan sejarah subjektivitas.", ["Discipline and Punish", "The History of Sexuality", "The Archaeology of Knowledge"], "modern_contemporary"),
]


def seed_catalog():
    for key, name, period, active, order, description in CATEGORIES:
        category = Category.query.filter_by(key=key).first()
        if not category:
            db.session.add(Category(key=key, name=name, period=period, active=active, sort_order=order, description=description))
        else:
            category.name = name
            category.period = period
            category.sort_order = order
            category.description = description
            # Jangan timpa pilihan admin atas status aktif.
    db.session.flush()
    category_map = {c.key: c for c in Category.query.all()}
    for slug, name, aliases, period, tradition, bio, works, category_key in PHILOSOPHERS:
        existing = Philosopher.query.filter_by(slug=slug).first()
        if existing:
            # Only populate the new scheduling family when absent/unclassified;
            # preserve any explicit administrator-maintained grouping.
            if not existing.tradition_family or existing.tradition_family == "Unclassified tradition":
                existing.tradition_family = infer_tradition_family(tradition, name)
            continue
        db.session.add(Philosopher(
            slug=slug, name=name, alternate_names=json.dumps(aliases, ensure_ascii=False),
            historical_period=period, philosophical_tradition=tradition,
            tradition_family=infer_tradition_family(tradition, name),
            biography=bio, major_works=json.dumps(works, ensure_ascii=False), active_status=True,
            category_id=category_map[category_key].id,
        ))
    # Backfill discovered/older directory records as well. Explicit administrator
    # groupings are preserved; only empty/default families are inferred.
    for existing in Philosopher.query.filter(
        db.or_(Philosopher.tradition_family.is_(None),
               Philosopher.tradition_family == "",
               Philosopher.tradition_family == "Unclassified tradition")
    ).all():
        existing.tradition_family = infer_tradition_family(
            existing.philosophical_tradition, existing.name
        )
    db.session.commit()
