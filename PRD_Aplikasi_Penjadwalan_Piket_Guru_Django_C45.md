# PRD — Aplikasi Penjadwalan Piket Guru
## Django + Tailwind CSS + Decision Tree C4.5

**Status:** Draft untuk acuan development  
**Versi:** 1.0  
**Konteks:** SMK Mahadhika 4 Jakarta  
**Platform:** Web application  
**Bahasa:** Indonesia

---

## 1. Ringkasan Produk

Aplikasi Penjadwalan Piket Guru merupakan aplikasi berbasis website untuk membantu sekolah menyusun jadwal piket guru mingguan secara otomatis, menggantikan proses manual. Admin mengelola data guru, periode dan hari sekolah, data ketersediaan, jadwal mengajar, serta riwayat piket.

Sistem menggunakan algoritma **Decision Tree C4.5** untuk mengklasifikasikan kandidat guru menjadi **Layak** atau **Tidak Layak** untuk slot penugasan tertentu. Setelah klasifikasi, mekanisme scheduler memilih guru yang akan mengisi setiap slot berdasarkan kelayakan, ketersediaan, bentrok mengajar, dan pemerataan piket selama empat minggu terakhir. Sistem berusaha menghindari guru yang sama mendapat lebih dari satu tugas dalam minggu yang sama, apabila kandidat mencukupi.

Admin dapat meninjau, mengubah, menyimpan jadwal final, dan mengekspor jadwal ke PDF atau Excel.

### 1.1 Problem Statement
- Penyusunan jadwal piket masih dilakukan secara manual.
- Admin membutuhkan cara praktis untuk mencari dan mengelola data guru.
- Pembagian tugas perlu mempertimbangkan ketersediaan, jadwal mengajar, dan riwayat piket.
- Hari sekolah dapat berubah setiap minggu, sehingga jadwal tidak dapat selalu menggunakan pola tetap.
- Sekolah membutuhkan jadwal yang mudah ditinjau, dicetak, dan dibagikan.

### 1.2 Product Vision
Menyediakan sistem penjadwalan piket mingguan yang praktis, transparan, fleksibel terhadap kalender sekolah, dan membantu pemerataan tugas guru dengan dukungan klasifikasi C4.5.

---

## 2. Tujuan Produk
1. Mengurangi proses penyusunan jadwal piket secara manual.
2. Menghasilkan jadwal piket mingguan melalui proses Generate oleh admin.
3. Mempertimbangkan kelayakan guru menggunakan C4.5.
4. Mempertimbangkan jadwal mengajar dan ketersediaan guru.
5. Mengusahakan pemerataan berdasarkan jumlah piket dalam empat minggu terakhir.
6. Menghindari pengulangan guru pada minggu yang sama jika kandidat mencukupi.
7. Memberi admin kemampuan untuk meninjau dan mengubah jadwal hasil Generate.
8. Menyediakan output jadwal dalam tampilan web, PDF, dan Excel.

## 3. Target Pengguna dan Role

### 3.1 Admin
Admin merupakan pengguna utama sistem.

Hak akses admin:
- Login dan logout.
- Melihat dashboard.
- Mengelola data guru (tambah, lihat, ubah, hapus/nonaktifkan).
- Mencari guru dan mengurutkan daftar A–Z.
- Mengelola data jadwal mengajar.
- Mengelola ketersediaan guru.
- Mengelola dataset historis berlabel.
- Menentukan periode jadwal dan hari sekolah.
- Menjalankan training model C4.5.
- Melakukan Generate jadwal.
- Meninjau, mengubah, Generate ulang, dan menyimpan jadwal.
- Melihat riwayat jadwal final.
- Mengekspor jadwal ke PDF dan Excel.

### 3.2 Guru
Pada MVP, guru tidak harus memiliki akun. Jadwal final dapat dicetak atau diekspor dan dibagikan oleh admin. Portal guru atau login guru dapat dipertimbangkan sebagai pengembangan berikutnya.

---

## 4. Ruang Lingkup

### 4.1 In Scope (MVP)
- Autentikasi admin.
- Dashboard.
- CRUD data guru.
- Pencarian guru dan sorting alfabetis A–Z.
- Pengelolaan jadwal mengajar.
- Pengelolaan ketersediaan guru.
- Pengelolaan data historis piket dan dataset training.
- Label dataset: Layak / Tidak Layak.
- Pengaturan periode jadwal mingguan.
- Pemilihan hari sekolah oleh admin per minggu.
- Training dan evaluasi model C4.5.
- Klasifikasi kandidat guru.
- Scheduler untuk mengisi slot piket.
- Fairness berdasarkan empat minggu terakhir.
- Pencegahan pengulangan guru dalam minggu yang sama jika memungkinkan.
- Preview, edit manual, Generate ulang, dan penyimpanan jadwal final.
- Riwayat jadwal.
- Ekspor PDF dan Excel.

### 4.2 Out of Scope (MVP)
- Akun/login guru.
- Notifikasi WhatsApp, SMS, atau push notification.
- Integrasi dengan sistem akademik/HR sekolah.
- Otomatisasi jadwal mengajar.
- Multi-school tenancy.
- Audit trail rinci atas setiap perubahan jadwal (sesuai keputusan diskusi: tidak diwajibkan).
- Optimasi matematis tingkat lanjut kecuali dibutuhkan pada iterasi berikutnya.

---

## 5. Konsep dan Aturan Penjadwalan

### 5.1 Slot Piket
- Default: satu guru per hari sekolah.
- Hari sekolah dipilih admin untuk setiap periode jadwal.
- Jumlah slot sama dengan jumlah hari yang dipilih, kecuali kebutuhan khusus ditambahkan pada pengembangan berikutnya.
- Sistem menyimpan tanggal aktual untuk setiap slot, bukan hanya nama hari.

### 5.2 Periode Jadwal
- Admin menentukan periode tanggal untuk jadwal yang akan dibuat.
- Default proses: Generate untuk minggu berikutnya.
- Admin dapat memilih hari sekolah dalam periode tersebut.
- Sistem memvalidasi bahwa hari yang dipilih berada dalam rentang periode.
- Sistem mencegah duplikasi jadwal final untuk periode yang sama, kecuali admin memilih tindakan yang sesuai (misalnya edit atau Generate ulang draft).

### 5.3 Kriteria Kandidat
Kriteria yang diperiksa scheduler:
1. Guru berstatus aktif.
2. Guru tersedia pada hari/tanggal slot.
3. Guru tidak bentrok dengan jadwal mengajar.
4. Guru memiliki hasil klasifikasi C4.5 Layak.
5. Beban piket historis empat minggu terakhir.
6. Guru belum dipilih pada periode minggu yang sama, jika kandidat lain tersedia.

### 5.4 Pemerataan (Fairness)
- Scheduler menghitung frekuensi piket guru dalam empat minggu sebelum tanggal slot/periode yang dijadwalkan.
- Guru dengan jumlah piket lebih rendah mendapat prioritas lebih tinggi.
- Jika frekuensi sama, scheduler menggunakan tie-breaker yang deterministik atau aturan yang terdokumentasi.
- Jadwal final menjadi histori yang digunakan pada periode Generate berikutnya.
- Data jadwal yang belum final tidak dihitung sebagai histori fairness.

### 5.5 Pengulangan Guru dalam Minggu yang Sama
- Sistem berusaha memilih guru yang belum mendapat slot pada minggu yang sama.
- Pengulangan tidak menjadi larangan absolut.
- Jika jumlah kandidat layak dan tersedia kurang dari jumlah slot, sistem dapat menampilkan slot yang belum terisi atau meminta keputusan admin.
- Sistem tidak boleh diam-diam melanggar kriteria wajib untuk mengisi slot.
- Jika fallback/pengulangan diizinkan admin, hasil harus diberi penanda/peringatan.

### 5.6 Fallback saat Kandidat Tidak Mencukupi
Rekomendasi perilaku:
- Jangan memilih guru berlabel Tidak Layak secara otomatis tanpa persetujuan.
- Tampilkan slot yang belum terisi.
- Berikan alasan, misalnya tidak ada guru tersedia, bentrok mengajar, tidak aktif, atau kandidat diklasifikasikan Tidak Layak.
- Admin dapat mengubah jadwal atau mengambil keputusan manual.
- Jika pengulangan guru yang masih memenuhi kriteria wajib diperlukan, sistem dapat menawarkan opsi tersebut dengan peringatan.

### 5.7 Status Jadwal
Status yang direkomendasikan:
- **Draft/Generated:** hasil Generate, belum final.
- **Final:** admin telah menyimpan dan menyetujui jadwal.
- **Published (opsional):** jadwal siap dibagikan/ditampilkan.

Status Published dapat ditunda dari MVP jika tidak diperlukan. Jadwal Final wajib menjadi data historis.

---

## 6. Algoritma Decision Tree C4.5

### 6.1 Fungsi C4.5
C4.5 berfungsi mengklasifikasikan kandidat guru pada slot tertentu menjadi:
- **Layak**
- **Tidak Layak**

C4.5 tidak bertugas memilih urutan jadwal final. Pemilihan guru final dilakukan oleh scheduler yang menggunakan keluaran klasifikasi dan aturan penjadwalan.

### 6.2 Dataset
Dataset historis sudah tersedia dan memiliki label Layak/Tidak Layak. Atribut yang dipakai harus ditentukan berdasarkan ketersediaan data dan relevansi dengan keputusan kelayakan.

Contoh atribut kandidat (finalisasi saat audit dataset):
- Hari/slot.
- Ketersediaan guru.
- Bentrok jadwal mengajar.
- Jumlah piket dalam jendela empat minggu.
- Status aktif.
- Atribut lain yang memang tersedia dan relevan.

Target/label:
- Layak.
- Tidak Layak.

**Catatan:** atribut dan definisi label perlu diperiksa terhadap dataset asli sebelum implementation. Jangan membuat label atau fitur berdasarkan asumsi.

### 6.3 Pipeline Training
1. Admin membuka menu Model C4.5.
2. Sistem menampilkan dataset dan status validasi.
3. Sistem memeriksa data kosong, duplikat, label, tipe atribut, dan kualitas data.
4. Data dipisahkan menjadi training dan testing dengan metode yang dipilih dan dicatat (misalnya holdout atau cross-validation, sesuai jumlah data).
5. C4.5 membentuk pohon menggunakan Gain Ratio.
6. Model dievaluasi.
7. Sistem menyimpan versi model dan tanggal training (minimum metadata model).
8. Model valid digunakan pada Generate jadwal.

### 6.4 Evaluasi Model
Metrik:
- Accuracy.
- Precision.
- Recall.
- F1-Score.
- Confusion Matrix (direkomendasikan).

Sistem menampilkan hasil evaluasi dan informasi dataset yang digunakan. Hasil metrik harus dihitung dari evaluasi aktual, bukan diisi manual atau dibuat-buat.

### 6.5 Model dan Generate
- Generate menggunakan model valid terakhir.
- Training tidak dilakukan otomatis setiap kali Generate.
- Admin dapat menjalankan training ulang ketika dataset diperbarui atau model perlu dievaluasi.
- Jika model belum tersedia/valid, sistem harus memberikan pesan yang jelas dan tidak menyatakan klasifikasi berhasil.

### 6.6 Keterbatasan C4.5
C4.5 adalah algoritma klasifikasi. Pemerataan jadwal, pemenuhan slot, dan pencegahan pengulangan dikelola scheduler melalui aturan, bukan dianggap sebagai kemampuan optimasi bawaan C4.5.

---

## 7. Alur Aplikasi (User Flow)

### 7.1 Setup Awal
1. Admin login.
2. Admin mengisi/mengimpor data guru.
3. Admin memasukkan jadwal mengajar.
4. Admin mengelola ketersediaan guru.
5. Admin memasukkan atau mengimpor data historis piket berlabel.
6. Sistem memvalidasi dataset.
7. Admin menjalankan training C4.5 dan melihat evaluasi model.

### 7.2 Generate Jadwal Mingguan
1. Admin membuka menu Jadwal Piket.
2. Admin memilih atau membuat periode minggu berikutnya.
3. Admin memilih hari sekolah pada periode tersebut.
4. Sistem membentuk slot piket sesuai hari pilihan (default satu guru per slot).
5. Admin klik **Generate Jadwal**.
6. Sistem mengambil data guru aktif, jadwal mengajar, ketersediaan, riwayat piket empat minggu terakhir, dan model C4.5 valid.
7. C4.5 mengklasifikasikan kandidat untuk setiap slot.
8. Scheduler memilih kandidat Layak dengan mempertimbangkan:
   - ketersediaan,
   - tidak bentrok mengajar,
   - jumlah piket empat minggu terakhir,
   - menghindari pengulangan dalam minggu yang sama.
9. Jika kandidat tidak cukup, sistem menampilkan slot belum terisi dan alasan; admin menentukan langkah.
10. Sistem menampilkan preview jadwal dan ringkasan pemerataan.
11. Admin dapat mengganti guru, Generate ulang, atau menyimpan.
12. Admin menyimpan jadwal final.
13. Jadwal final tersedia di halaman riwayat dan untuk export.

### 7.3 Export
- Admin membuka jadwal final.
- Admin memilih PDF atau Excel.
- File dihasilkan dari data jadwal final yang sama dengan tampilan web.
- Ekspor mencantumkan periode, tanggal, hari, nama guru, dan informasi sekolah (jika konfigurasi tersedia).

---

## 8. Sitemap / Struktur Menu
1. Dashboard
2. Data Guru
3. Jadwal Mengajar
4. Ketersediaan Guru
5. Dataset Historis / Data Training
6. Model C4.5
   - Dataset
   - Training
   - Evaluasi
   - Pohon/Rules (jika visualisasi tersedia)
7. Jadwal Piket
   - Jadwal Mingguan
   - Generate Jadwal
   - Preview Draft
   - Riwayat Jadwal
8. Laporan / Export
9. Pengaturan
10. Logout

---

## 9. Functional Requirements

### FR-01 Autentikasi
- Admin dapat login menggunakan kredensial.
- Admin dapat logout.
- Halaman administrasi harus memerlukan autentikasi.
- Sistem menampilkan pesan error yang aman ketika login gagal.

### FR-02 Dashboard
- Menampilkan ringkasan jumlah guru aktif.
- Menampilkan jadwal terbaru/final.
- Menampilkan jumlah slot periode berjalan dan status pengisian.
- Menampilkan ringkasan beban piket (opsional untuk MVP).
- Menampilkan akses cepat ke Generate jadwal.

### FR-03 Data Guru
- Admin dapat menambah, melihat, mengubah, dan menonaktifkan guru.
- Admin dapat mencari guru berdasarkan nama.
- Daftar guru dapat diurutkan A–Z secara default.
- Guru nonaktif tidak menjadi kandidat Generate.
- Sistem mencegah data guru duplikat berdasarkan aturan identitas yang ditentukan.

### FR-04 Jadwal Mengajar
- Admin dapat memasukkan, mengubah, dan menghapus jadwal mengajar.
- Data jadwal mengajar dapat dikaitkan dengan guru dan hari/tanggal serta jam.
- Scheduler memeriksa bentrok dengan slot piket sesuai aturan sekolah.

### FR-05 Ketersediaan Guru
- Admin dapat mengelola ketersediaan guru untuk hari/tanggal.
- Status ketersediaan dapat berupa tersedia/tidak tersedia (atau status yang disepakati).
- Data ketersediaan digunakan pada proses Generate.

### FR-06 Dataset Historis
- Admin dapat memasukkan/import data historis.
- Dataset memiliki label Layak/Tidak Layak.
- Sistem memvalidasi format, label, dan atribut wajib.
- Sistem menyediakan ringkasan jumlah data dan kelas.

### FR-07 Training C4.5
- Admin dapat menjalankan training model.
- Sistem memvalidasi dataset sebelum training.
- Sistem menampilkan hasil evaluasi.
- Sistem menyimpan metadata model yang valid.
- Sistem memberi status apabila model belum siap.

### FR-08 Pengaturan Periode dan Hari Sekolah
- Admin dapat menentukan periode jadwal.
- Admin memilih hari sekolah setiap minggu.
- Sistem membentuk slot satu guru per hari sekolah secara default.
- Sistem memvalidasi tanggal dan hari pilihan.

### FR-09 Generate Jadwal
- Admin dapat Generate jadwal periode yang dipilih.
- Sistem menggunakan model C4.5 valid.
- Sistem memeriksa data guru, ketersediaan, jadwal mengajar, dan histori fairness.
- Sistem menghasilkan draft jadwal.
- Sistem menampilkan slot kosong dan alasan apabila kandidat tidak cukup.
- Generate ulang draft tidak membuat jadwal final duplikat.

### FR-10 Scheduler dan Fairness
- Prioritas kandidat Layak dan memenuhi constraint wajib.
- Prioritas pemerataan menggunakan jumlah piket empat minggu terakhir.
- Sistem menghindari pengulangan guru dalam satu minggu apabila kandidat lain mencukupi.
- Tie-breaker terdokumentasi dan dapat direproduksi.
- Sistem memberi peringatan apabila pengulangan atau slot tidak terisi terjadi.

### FR-11 Preview dan Edit
- Admin dapat melihat draft jadwal.
- Admin dapat mengganti guru untuk slot tertentu.
- Pilihan manual tetap diperiksa terhadap ketersediaan dan bentrok.
- Admin dapat Generate ulang.
- Admin dapat menyimpan jadwal final.

### FR-12 Riwayat Jadwal
- Jadwal final tersimpan dan dapat ditinjau kembali.
- Riwayat digunakan untuk perhitungan fairness periode berikutnya.
- Draft tidak dihitung sebagai histori fairness.
- Sistem dapat memfilter riwayat berdasarkan periode.

### FR-13 Export
- Admin dapat export jadwal final ke PDF.
- Admin dapat export jadwal final ke Excel.
- Export memuat periode dan slot jadwal yang sama dengan tampilan sistem.

### FR-14 Pengaturan
- Admin dapat mengelola konfigurasi dasar sekolah.
- Admin dapat menentukan aturan/parameter scheduler yang disepakati.
- Parameter penting harus memiliki nilai default yang jelas.

---

## 10. Non-Functional Requirements

### NFR-01 Usability
- Antarmuka responsif desktop, tablet, dan mobile.
- Bahasa antarmuka Indonesia.
- Navigasi konsisten.
- Form memiliki validasi dan pesan error yang mudah dipahami.

### NFR-02 Performance
- Operasi CRUD umum memiliki waktu respons wajar pada volume data sekolah.
- Generate jadwal dan training menampilkan status proses bila membutuhkan waktu.
- Performa diuji menggunakan data representatif.

### NFR-03 Security
- Autentikasi admin.
- Password disimpan menggunakan mekanisme hashing Django.
- Validasi input.
- Proteksi CSRF aktif.
- Hak akses halaman admin dibatasi.
- File import dan export divalidasi.
- Tidak menampilkan stack trace atau data sensitif kepada pengguna.

### NFR-04 Reliability
- Jadwal final tidak hilang akibat Generate draft berikutnya.
- Generate ulang tidak menimpa jadwal final tanpa konfirmasi.
- Transaksi database digunakan untuk penyimpanan jadwal final agar konsisten.
- Error ditangani dan ditampilkan secara informatif.

### NFR-05 Maintainability
- Struktur aplikasi Django berbasis app/module.
- Logic C4.5 dan scheduler dipisahkan dari view.
- Validasi dan aturan penjadwalan memiliki test.
- Konfigurasi sensitif menggunakan environment variables.

### NFR-06 Data Integrity
- Relasi guru dan jadwal konsisten.
- Slot dalam periode memiliki tanggal yang valid.
- Data historis dan jadwal final dapat dibedakan dari draft.
- Penghapusan data guru yang sudah memiliki histori sebaiknya menggunakan status nonaktif atau aturan referensial yang aman.

---

## 11. Rancangan Data (High-Level)

Rancangan berikut merupakan model konseptual awal dan perlu diselaraskan dengan dataset serta implementasi sekolah.

### 11.1 Teacher
- id
- teacher_code (opsional, jika tersedia)
- full_name
- status_active
- created_at
- updated_at

### 11.2 TeachingSchedule
- id
- teacher (FK)
- date/day
- start_time
- end_time
- subject/class (opsional sesuai data)
- notes (opsional)

### 11.3 TeacherAvailability
- id
- teacher (FK)
- date/day
- available_status
- notes (opsional)

### 11.4 DutyPeriod
- id
- start_date
- end_date
- selected_school_days
- status (Draft/Final/Published sesuai implementasi)
- created_at

### 11.5 DutySlot
- id
- period (FK)
- duty_date
- weekday
- required_count (default 1, jika fleksibilitas jumlah petugas disiapkan)
- assigned_teacher (FK, nullable untuk draft/slot kosong)
- classification_result (Layak/Tidak Layak jika disimpan)
- slot_status

### 11.6 HistoricalDuty / FinalDutyRecord
- id
- teacher (FK atau snapshot nama)
- duty_date
- weekday
- source (historical import / final schedule)
- label (Layak/Tidak Layak bila record dataset training)
- attributes_snapshot (opsional; struktur perlu disesuaikan dataset)

### 11.7 TrainingDatasetRecord
- id
- attributes sesuai dataset aktual
- target_label (Layak/Tidak Layak)
- imported_at
- source_file (opsional)

### 11.8 ModelTrainingRun
- id
- trained_at
- dataset_version/identifier
- evaluation_method
- accuracy
- precision
- recall
- f1_score
- confusion_matrix (opsional)
- model_status
- model_artifact/reference (sesuai strategi penyimpanan)

### 11.9 Admin User
Menggunakan model autentikasi Django (default atau custom jika kebutuhan identitas pengguna mengharuskan).

**Catatan desain:** snapshot atribut dan dataset training perlu dirancang setelah format dataset asli diperiksa. Jangan mengasumsikan kolom dataset sebelum audit data.

---

## 12. Rekomendasi Arsitektur Teknis

### 12.1 Stack
- Python (versi kompatibel dengan Django dan dependency).
- Django.
- MySQL.
- Tailwind CSS.
- Django Templates.
- JavaScript untuk interaksi UI.
- Library C4.5 atau implementasi algoritma yang tervalidasi sesuai kebutuhan skripsi.
- Library export PDF dan Excel dipilih saat implementation planning.

### 12.2 Pendekatan Frontend
- Django Templates untuk render server-side.
- Tailwind CSS untuk design system dan responsive styling.
- Komponen UI reusable: sidebar, navbar, table, modal, form, badge/status, pagination, alert.
- JavaScript digunakan seperlunya untuk search/filter, modal, preview, dan interaksi.

### 12.3 Pemisahan Logic
Rekomendasi modul:
- `teachers`: data guru.
- `teaching_schedules`: jadwal mengajar.
- `availability`: ketersediaan.
- `historical_data`: data historis dan dataset.
- `decision_tree`: training, prediction, evaluation.
- `scheduling`: period, slot, scheduler, fairness.
- `reports`: PDF/Excel.
- `accounts`: autentikasi/admin.

Logic algoritma tidak diletakkan langsung di view. View mengorkestrasi request, service menangani business logic, model mengelola data.

---

## 13. UI Pages dan Kebutuhan Tampilan

### 13.1 Login
- Username/password.
- Validasi.
- Error state.

### 13.2 Dashboard
- Kartu total guru aktif.
- Jadwal minggu ini/berikutnya.
- Status model C4.5 (belum training/valid).
- Ringkasan fairness atau distribusi piket.
- Quick action Generate.

### 13.3 Data Guru
- Tabel nama A–Z.
- Search.
- Filter aktif/nonaktif.
- Pagination.
- Form tambah/edit.
- Detail guru dan ringkasan histori piket.

### 13.4 Jadwal Mengajar
- Tabel atau tampilan per hari.
- Filter guru.
- Form tambah/edit.
- Validasi jam dan hari.

### 13.5 Ketersediaan
- Daftar ketersediaan per periode/hari.
- Form input dan edit.
- Filter periode dan guru.

### 13.6 Dataset Historis
- Tabel dataset.
- Import data (opsional untuk MVP, namun direkomendasikan).
- Validasi data.
- Ringkasan label dan atribut.

### 13.7 Model C4.5
- Status model.
- Dataset yang digunakan.
- Tombol training.
- Metrik evaluasi.
- Confusion matrix.
- Pohon/rules jika dapat divisualisasikan.
- Tanggal training.

### 13.8 Generate Jadwal
- Pemilih periode.
- Pemilih hari sekolah.
- Ringkasan slot.
- Tombol Generate.
- Loading/progress state.
- Preview draft.
- Ringkasan fairness.
- Indikator slot kosong dan alasan.
- Edit guru per slot.
- Generate ulang.
- Simpan final.

### 13.9 Riwayat Jadwal
- Daftar periode.
- Status.
- Detail jadwal.
- Filter tanggal.
- Export.

### 13.10 Export
- Preview/konfirmasi.
- PDF.
- Excel.
- Format yang mudah dicetak.

---

## 14. Acceptance Criteria

### AC-01 Login
- Admin dapat login dengan kredensial valid.
- Login tidak valid menampilkan pesan error dan tidak memberi akses.

### AC-02 Data Guru
- Admin dapat menambah, mengubah, dan menonaktifkan guru.
- Pencarian nama berfungsi.
- Sorting A–Z benar.
- Guru nonaktif tidak masuk kandidat Generate.

### AC-03 Hari Sekolah
- Admin dapat memilih hari sekolah pada periode yang ditentukan.
- Sistem membentuk slot sesuai pilihan.
- Sistem memvalidasi tanggal dan periode.

### AC-04 C4.5
- Dataset berlabel dapat divalidasi.
- Training berjalan jika dataset memenuhi syarat.
- Evaluasi menampilkan metrik hasil aktual.
- Model valid tersedia untuk proses klasifikasi.

### AC-05 Generate
- Generate menggunakan model valid.
- Kandidat diperiksa terhadap ketersediaan dan bentrok mengajar.
- Kandidat Tidak Layak tidak dipilih secara normal.
- Fairness 4 minggu diperhitungkan.
- Pengulangan dalam minggu dihindari jika kandidat mencukupi.
- Slot yang tidak dapat diisi diberi peringatan dan alasan.
- Draft dapat ditinjau sebelum final.

### AC-06 Edit dan Simpan
- Admin dapat mengganti guru.
- Sistem memvalidasi pilihan manual.
- Jadwal final tersimpan dan dapat dilihat kembali.
- Generate ulang draft tidak menghapus jadwal final tanpa konfirmasi.

### AC-07 Riwayat
- Jadwal final menjadi histori.
- Histori dipakai untuk fairness empat minggu.
- Draft tidak dihitung sebagai histori.

### AC-08 Export
- PDF dan Excel berhasil dibuat.
- Isi export sesuai jadwal final yang ditampilkan.

---

## 15. Testing Plan (High-Level)

### Functional Testing
- Login/logout.
- CRUD guru.
- Search dan sorting A–Z.
- CRUD jadwal mengajar.
- CRUD ketersediaan.
- Import/validasi dataset.
- Training C4.5.
- Generate slot dan jadwal.
- Fairness.
- Pengulangan/fallback.
- Edit jadwal.
- Finalisasi.
- Riwayat.
- Export PDF dan Excel.

### White Box Testing
- Unit test untuk fungsi scheduler.
- Statement/branch coverage pada logic penting.
- Uji path kondisi ketersediaan, bentrok, klasifikasi, fairness, dan fallback.
- Cyclomatic complexity dapat dihitung untuk fungsi yang dipilih sesuai metodologi skripsi.

### Black Box Testing
- Input valid dan invalid.
- Guru aktif/nonaktif.
- Ketersediaan.
- Bentrok mengajar.
- Kandidat Layak/Tidak Layak.
- Kandidat tidak cukup.
- Hari sekolah berbeda.
- Generate ulang.
- Edit manual.
- Simpan final.
- Export.

### Model Evaluation
- Train/test split atau cross-validation yang dipilih dan didokumentasikan.
- Accuracy, Precision, Recall, F1-Score.
- Confusion matrix.
- Evaluasi hanya menggunakan data yang benar-benar tersedia.

---

## 16. Risiko dan Mitigasi

| Risiko | Mitigasi |
|---|---|
| Data historis tidak konsisten | Validasi dataset, pemeriksaan duplikat, dokumentasikan preprocessing |
| Dataset kecil atau tidak seimbang | Gunakan metode evaluasi yang sesuai; laporkan keterbatasan |
| Label historis bias terhadap keputusan lama | Audit definisi label dan atribut, hindari data leakage |
| Kandidat Layak tidak cukup | Tampilkan slot kosong/alasan dan keputusan admin; jangan melanggar constraint diam-diam |
| Data ketersediaan belum diisi | Beri indikator data belum lengkap dan minta admin melengkapi |
| Jadwal mengajar tidak lengkap | Validasi sebelum Generate dan beri peringatan |
| Jadwal final terduplikasi | Validasi periode dan status jadwal, transaksi database |
| Training menghasilkan model tidak valid | Validasi data dan tampilkan status; jangan gunakan model invalid |
| Export berbeda dengan jadwal website | Export dari sumber data jadwal final yang sama |

---

## 17. Prioritas Development

### Phase 1 — Foundation
- Setup Django project.
- Setup MySQL.
- Setup Tailwind CSS.
- Authentication.
- Layout dan navigation.
- Teacher CRUD.

### Phase 2 — Data Preparation
- Teaching schedule.
- Availability.
- Historical duty data.
- Dataset import and validation.

### Phase 3 — C4.5
- Implementasi/konfigurasi C4.5.
- Training pipeline.
- Evaluation metrics.
- Model persistence/version metadata.

### Phase 4 — Scheduling
- Duty period.
- School-day selection.
- Candidate classification.
- Fairness window 4 minggu.
- Duplicate avoidance.
- Fallback and warnings.
- Draft preview/edit/finalize.

### Phase 5 — Reporting
- Schedule history.
- PDF export.
- Excel export.

### Phase 6 — Testing & Polish
- Unit tests.
- White Box coverage.
- Black Box test cases.
- Responsive UI.
- Bug fixing.
- Documentation.

---

## 18. Keputusan Konsep yang Sudah Disepakati

| Item | Keputusan |
|---|---|
| Framework | Django |
| CSS/UI | Tailwind CSS |
| Database | MySQL |
| Platform | Website |
| User utama | Admin |
| Petugas per hari | Default 1 guru |
| Hari sekolah | Admin memilih setiap minggu |
| Jadwal dibuat | Admin klik Generate |
| Target model C4.5 | Layak / Tidak Layak |
| Dataset | Data historis berlabel sudah tersedia |
| Peran C4.5 | Klasifikasi kelayakan kandidat |
| Peran scheduler | Menentukan penugasan final |
| Fairness | Piket 4 minggu terakhir |
| Pengulangan mingguan | Dihindari jika memungkinkan |
| Fallback | Slot kosong/peringatan dan keputusan admin jika kandidat tidak cukup |
| Edit | Admin boleh mengubah jadwal |
| Audit perubahan | Tidak wajib |
| Histori jadwal final | Tetap disimpan |
| Output | Web table, PDF, Excel |
| Training | Admin dapat menjalankan training |
| Evaluasi | Accuracy, Precision, Recall, F1-Score |

---

## 19. Open Questions sebelum Implementation Planning

Hal-hal berikut belum perlu menghambat pembuatan PRD, tetapi harus dikonfirmasi saat audit data dan perencanaan teknis:

1. Format dan kolom dataset historis yang sebenarnya.
2. Definisi/asal label Layak dan Tidak Layak.
3. Atribut final C4.5.
4. Jumlah dan kualitas data historis.
5. Apakah ketersediaan dimasukkan per tanggal, per hari, atau pola mingguan.
6. Apakah jadwal mengajar berbasis jam tersedia untuk pengecekan bentrok.
7. Tie-breaker scheduler (random reproducible atau aturan rotasi tambahan).
8. Apakah status Published diperlukan pada MVP.
9. Apakah impor dataset/guru dari Excel dibutuhkan sejak MVP.
10. Library dan strategi implementasi C4.5 yang akan digunakan agar sesuai kebutuhan metodologi penelitian.

---

## 20. Definition of Done (MVP)

MVP dianggap selesai apabila:
- Admin dapat login.
- Admin dapat mengelola data guru dan menemukan guru melalui search/sorting A–Z.
- Admin dapat mengelola jadwal mengajar dan ketersediaan.
- Dataset historis berlabel dapat dimasukkan dan divalidasi.
- Model C4.5 dapat dilatih dan dievaluasi.
- Admin dapat menentukan periode dan hari sekolah.
- Sistem dapat Generate draft jadwal menggunakan C4.5 dan scheduler.
- Scheduler memperhitungkan constraint wajib dan fairness empat minggu.
- Sistem menghindari pengulangan dalam minggu jika kandidat mencukupi.
- Sistem menampilkan slot kosong dan alasan saat kandidat tidak mencukupi.
- Admin dapat review, edit, dan menyimpan jadwal final.
- Histori jadwal final tersimpan dan digunakan untuk fairness.
- PDF dan Excel dapat diekspor.
- Pengujian functional, White Box, Black Box, dan evaluasi model terdokumentasi.
- UI responsif dan pesan error dapat dipahami pengguna.

---

## 21. Catatan Implementasi

Dokumen PRD ini adalah acuan product dan development, bukan pengganti audit dataset, rancangan database detail, atau spesifikasi implementasi algoritma. Sebelum implementasi C4.5, dataset historis asli harus diperiksa agar atribut, label, preprocessing, pembagian data, dan evaluasi model sesuai data aktual. Aturan scheduler harus dibuat eksplisit, dapat diuji, dan tidak diam-diam mengabaikan kondisi kelayakan.
