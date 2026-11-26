# BAB IV — HASIL DAN PEMBAHASAN

> **Catatan penggunaan dokumen ini**
> Dokumen ini adalah *draft bantu penulisan* Bab IV yang disusun berdasarkan implementasi nyata proyek Django **SISKEPI** di folder ini, bukan contoh generik.
> Seluruh angka pengujian (jumlah test, durasi, metrik model, jumlah dataset) diambil dari eksekusi aktual saat dokumen ini dibuat dan perlu diperbarui kembali bila kode/dataset berubah.
> Placeholder bertanda `[Gambar 4.x — ...]` wajib diganti dengan screenshot aplikasi yang dijalankan pada browser.
> Placeholder `☐` pada tabel pengujian manual wajib diisi hasil pengujian Saudara (centang `✓` bila sesuai harapan, atau tulis temuan bila tidak sesuai).

---

## Pemetaan Bab ke Kode Implementasi

| Subbab | Sumber utama di proyek |
|---|---|
| 4.1 Spesifikasi Hardware dan Software | Lingkungan eksekusi Python, Django, SQLite, ReportLab, OpenPyXL |
| 4.2 Implementasi Antarmuka | `templates/**/*.html`, `*/views.py`, `*/forms.py`, `*/urls.py` |
| 4.3.1 Pengujian White Box | `scheduling/services.py`, `decision_tree/c45.py`, `decision_tree/services.py` |
| 4.3.2 Pengujian Black Box | `*/tests.py`, `*/views.py`, `reports/services.py` |

---

# 4.1 Spesifikasi Hardware dan Software

Implementasi dan pengujian sistem dilakukan pada satu perangkat komputer dengan konfigurasi yang dijelaskan pada subbab ini. Spesifikasi yang dicantumkan adalah konfigurasi **nyata** yang digunakan selama pengembangan, sedangkan spesifikasi minimum dan rekomendasi disertakan agar aplikasi dapat dijalankan pada perangkat lain.

## 4.1.1 Spesifikasi Hardware

Perangkat keras yang digunakan untuk menjalankan server pengembangan Django, basis data SQLite, proses training C4.5, dan pengujian otomatis adalah sebagai berikut.

**Tabel 4.1 Spesifikasi hardware perangkat uji**

| No | Komponen | Spesifikasi | Keterangan |
|---|---|---|---|
| 1 | Prosesor | Intel Core i7-10510U, 4 core / 8 thread, 1,80 GHz | Menjalankan server Django, training C4.5, dan test runner |
| 2 | Memori (RAM) | 16 GB (15,8 GB terbaca sistem) | Cukup untuk server pengembangan, browser, dan basis data |
| 3 | Penyimpanan | SSD NVMe Toshiba KBG40ZNT512G, kapasitas 512 GB (477 GB terbaca) | Menyimpan proyek, virtual environment, dan `db.sqlite3` |
| 4 | Kartu Grafis | AMD Radeon RX 640 | Tidak digunakan secara khusus; aplikasi berbasis web |
| 5 | Sistem Operasi | Windows 11 Pro 64-bit (build 10.0.26300) | Sistem operasi perangkat uji |
| 6 | Jaringan | Koneksi internet | Diperlukan untuk memuat Tailwind CSS via CDN dan instalasi paket Python |
| 7 | Perangkat I/O | Keyboard, mouse, layar | Interaksi dengan aplikasi melalui browser |

Aplikasi ini tidak membutuhkan GPU khusus karena seluruh proses — termasuk perhitungan entropy, gain ratio, dan pembangunan pohon keputusan — dijalankan di CPU dengan ukuran dataset yang kecil. Spesifikasi minimum yang disarankan untuk menjalankan aplikasi adalah sebagai berikut.

**Tabel 4.2 Spesifikasi minimum dan rekomendasi**

| Komponen | Minimum | Rekomendasi |
|---|---|---|
| Prosesor | Dual-core 2,0 GHz | Quad-core 2,5 GHz atau lebih |
| RAM | 4 GB | 8 GB atau lebih |
| Penyimpanan kosong | 2 GB | 10 GB (SSD) |
| Resolusi layar | 1366 × 768 | 1920 × 1080 |
| Jaringan | Internet (untuk CDN Tailwind) | Internet stabil |
| Browser | Chrome/Edge/Firefox versi modern | Chrome/Edge versi terbaru |

## 4.1.2 Spesifikasi Software

Perangkat lunak yang digunakan terdiri atas sistem operasi, bahasa pemrograman, framework, basis data, pustaka pendukung, dan browser. Versi di bawah ini sesuai dengan lingkungan virtual proyek (`venv`) yang dipakai saat pengujian.

**Tabel 4.3 Spesifikasi software perangkat uji**

| No | Perangkat Lunak | Versi | Fungsi |
|---|---|---|---|
| 1 | Windows 11 Pro 64-bit | 10.0.26300 | Sistem operasi |
| 2 | Python | 3.12.10 | Bahasa pemrograman utama |
| 3 | Django | 6.0.5 | Framework web (routing, ORM, template, autentikasi) |
| 4 | SQLite | 3.49.1 | Basis data pengembangan |
| 5 | Tailwind CSS | via CDN | Framework CSS untuk tampilan antarmuka |
| 6 | ReportLab | 5.1.2 | Pembuatan berkas PDF jadwal piket |
| 7 | OpenPyXL | 3.1.5 | Pembuatan berkas Excel (`.xlsx`) jadwal piket |
| 8 | tzdata | 2026.2 | Data zona waktu (Asia/Jakarta) |
| 9 | asgiref | 3.11.1 | Lapisan ASGI yang dibutuhkan Django |
| 10 | sqlparse | 0.5.5 | Pemformatan SQL yang dibutuhkan Django |
| 11 | Browser (Chrome/Edge) | versi modern | Menjalankan dan menguji antarmuka |
| 12 | Git Bash | — | Terminal untuk menjalankan perintah `manage.py` |

**Tabel 4.4 Pustaka Python pihak ketiga yang dipakai langsung**

| Pustaka | Versi | Digunakan pada |
|---|---|---|
| Django | 6.0.5 | Seluruh aplikasi |
| ReportLab | 5.1.2 | `reports/services.py` — `generate_schedule_pdf()` |
| OpenPyXL | 3.1.5 | `reports/services.py` — `generate_schedule_excel()` |

> **Catatan implementasi.** Rancangan fisik basis data pada Bab III ditulis dengan tipe data umum MySQL 8 agar mudah diimplementasikan pada lingkungan produksi. Pada implementasi dan pengujian Bab IV, basis data yang digunakan adalah **SQLite 3.49.1** karena bersifat portabel dan tidak memerlukan server terpisah. Django ORM memisahkan logika aplikasi dari mesin basis data, sehingga perpindahan ke MySQL hanya memerlukan perubahan konfigurasi `DATABASES` dan migrasi ulang.

Pemeriksaan konfigurasi dan seluruh pengujian dijalankan melalui perintah berikut.

```bash
# Memeriksa konfigurasi proyek
python manage.py check

# Menjalankan seluruh test suite
python manage.py test --verbosity 2
```

---

# 4.2 Implementasi Antarmuka

Antarmuka SISKEPI diimplementasikan menggunakan **Django Template** dengan pola *template inheritance*. Seluruh halaman kecuali halaman login mewarisi `templates/base.html`, yang menyediakan:

1. **Sidebar navigasi** berwarna gelap (`bg-slate-900`) yang dapat disembunyikan pada layar kecil.
2. **Header halaman** yang menampilkan judul dan tombol aksi cepat “+ Generate Jadwal”.
3. **Area pesan** (`django.contrib.messages`) dengan warna berbeda untuk sukses, peringatan, error, dan informasi.
4. **Komponen CSS** yang didefinisikan sekali di `base.html`: `.card`, `.btn-primary`, `.btn-secondary`, `.btn-danger`, dan `.form-input`.

Tailwind CSS dimuat melalui CDN sehingga tidak diperlukan proses *build* frontend. Pola warna yang konsisten digunakan untuk status: hijau (`emerald`) untuk terisi/layak, kuning (`amber`) untuk peringatan/pengulangan, merah (`rose`) untuk kosong/tidak layak, dan indigo untuk aksi utama.

**Tabel 4.5 Pemetaan halaman, URL, dan template**

| No | Halaman | URL | Template |
|---|---|---|---|
| 1 | Login | `/login/` | `accounts/login.html` |
| 2 | Dashboard | `/` | `accounts/dashboard.html` |
| 3 | Data Guru | `/guru/` | `teachers/list.html`, `teachers/form.html`, `teachers/detail.html` |
| 4 | Jadwal Mengajar | `/jadwal-mengajar/` | `teaching_schedules/list.html`, `teaching_schedules/form.html` |
| 5 | Ketersediaan Guru | `/ketersediaan/` | `availability/list.html`, `availability/form.html` |
| 6 | Dataset Historis | `/dataset/` | `historical_data/list.html`, `historical_data/form.html` |
| 7 | Model C4.5 | `/model-c45/` | `decision_tree/index.html` |
| 8 | Generate Jadwal | `/jadwal-piket/` | `scheduling/generate.html` |
| 9 | Preview & Edit Draft | `/jadwal-piket/draft/<id>/` | `scheduling/preview.html` |
| 10 | Riwayat Jadwal | `/jadwal-piket/riwayat/` | `scheduling/history.html` |
| 11 | Detail Jadwal Final | `/jadwal-piket/riwayat/<id>/` | `scheduling/detail.html` |
| 12 | Laporan & Export | `/laporan/` | `reports/index.html` |
| 13 | Pengaturan | `/pengaturan/` | `accounts/settings.html` |

## 4.2.1 Halaman Login

Halaman login merupakan satu-satunya halaman yang tidak memakai sidebar. Halaman ini menggunakan layout terpusat (`flex items-center justify-center`) dengan kartu putih berukuran maksimum `max-w-md`. Komponen yang ditampilkan:

1. Logo teks **SK** dan judul **SISKEPI** beserta subjudul “Aplikasi Penjadwalan Piket Guru — SMK Mahadhika 4 Jakarta”.
2. Kotak error (`form.non_field_errors`) berwarna merah muda bila autentikasi gagal.
3. Kotak pesan sistem (misalnya pesan logout) berwarna biru muda.
4. Field **Username** dan **Password**, tombol **Masuk ke Sistem**, serta token CSRF.

Alur kerja: pengguna membuka halaman yang dilindungi → Django mengalihkan ke `/login/?next=...` → pengguna mengisi kredensial → bila valid diarahkan ke Dashboard, bila tidak valid muncul pesan error tanpa membocorkan informasi akun.

> **[Gambar 4.1 — Halaman Login SISKEPI]**
> *Placeholder: screenshot halaman `/login/` dalam keadaan kosong.*

## 4.2.2 Halaman Dashboard

Dashboard menampilkan ringkasan kondisi penjadwalan dalam dua kartu statistik dan dua panel data:

1. **Kartu Guru Aktif** — menampilkan jumlah guru aktif dibanding total guru, dengan tautan “Kelola Data Guru”.
2. **Kartu Slot Periode Terbaru** — menampilkan rasio slot terisi/total slot pada periode terbaru beserta status periode (Draft/Final).
3. **Tabel Jadwal Piket Terbaru** — kolom Tanggal, Hari, Guru Bertugas, dan Status. Guru yang belum terisi ditampilkan merah (“Belum Terisi”); status memakai badge hijau/kuning/merah.
4. **Panel Ringkasan Beban Piket** — daftar maksimal 8 guru aktif beserta jumlah piket final dalam jendela fairness (default 4 minggu), diurutkan dari beban terbanyak agar ketimpangan pemerataan mudah terlihat.

Bila belum ada periode, tabel menampilkan pesan kosong dan kartu slot menampilkan “Belum ada periode”. Tombol pada header dan kartu mengarahkan pengguna ke halaman Generate Jadwal.

> **[Gambar 4.2 — Halaman Dashboard]**
> *Placeholder: screenshot dashboard yang sudah memiliki minimal satu periode dan data piket final.*

## 4.2.3 Halaman Data Guru

Halaman Data Guru terdiri atas tiga tampilan: daftar, form tambah/ubah, dan detail.

**a. Daftar guru.** Menampilkan kolom Kode Guru, Nama Lengkap, Mata Pelajaran, Status, dan Aksi. Fitur yang tersedia:

1. Pencarian kata kunci `q` yang mencocokkan nama, kode guru, dan mata pelajaran (`icontains`).
2. Filter status: semua, aktif, atau nonaktif.
3. Pengurutan alfabetis berdasarkan nama (`ordering = ['full_name']`).
4. Pagination 15 baris per halaman.
5. Aksi lihat detail, ubah, dan tombol aktif/nonaktif.

**b. Form guru.** Field yang diisi: Kode Guru, Nama Lengkap, NIP/NUPTK, Mata Pelajaran, No. Telepon, dan Status Aktif. Validasi model menolak nama guru yang sama tanpa membedakan huruf besar/kecil (`full_name__iexact`) dan menjaga kode guru tetap unik.

**c. Detail guru.** Menampilkan profil guru, daftar jadwal mengajar, daftar ketersediaan, dan histori piket final (maksimal 20 catatan terakhir) sehingga admin dapat menelusuri penyebab seorang guru jarang/tidak pernah mendapat piket.

> **[Gambar 4.3 — Halaman Daftar Data Guru]**
> *Placeholder: screenshot `/guru/` dengan fitur pencarian dan filter status terlihat.*

> **[Gambar 4.4 — Form Tambah/Ubah Data Guru]**
> *Placeholder: screenshot form guru beserta pesan validasi (misalnya nama duplikat).*

## 4.2.4 Halaman Jadwal Mengajar

Halaman ini mengelola jadwal mengajar yang menjadi dasar pengecekan bentrok waktu dengan jam piket.

**a. Daftar jadwal.** Kolom yang ditampilkan: Guru, Hari/Tanggal, Jam, Mata Pelajaran/Kelas, dan Aksi. Filter tersedia berdasarkan guru dan hari. Jadwal dapat berupa jadwal mingguan (`weekday` terisi, `specific_date` kosong) atau jadwal pada tanggal tertentu (`specific_date` terisi).

**b. Form jadwal.** Field: Guru, Hari, Tanggal Spesifik (opsional), Jam Mulai, Jam Selesai, Mata Pelajaran, Kelas, dan Catatan. Bila tanggal spesifik diisi, jadwal berlaku pada tanggal tersebut; bila kosong, jadwal berlaku setiap minggu pada hari yang dipilih.

**c. Aturan bentrok.** Dua interval dianggap bentrok bila `start_time < duty_end_time` **dan** `end_time > duty_start_time`. Dengan jam piket default 07.00–15.00, jadwal mengajar 08.00–10.00 dianggap bentrok, sedangkan jadwal yang berakhir tepat pukul 07.00 atau dimulai tepat pukul 15.00 tidak dianggap bentrok (batas menggunakan perbandingan ketat).

> **[Gambar 4.5 — Halaman Jadwal Mengajar]**
> *Placeholder: screenshot daftar jadwal mengajar dan form tambah jadwal.*

## 4.2.5 Halaman Ketersediaan Guru

Halaman Ketersediaan Guru mencatat guru yang tidak dapat bertugas, baik pada tanggal tertentu maupun secara rutin setiap minggu.

**a. Daftar ketersediaan.** Kolom: Guru, Tanggal/Hari, Status (Tersedia/Tidak Tersedia), Catatan, dan Aksi. Filter tersedia berdasarkan guru dan status. Pagination 20 baris per halaman.

**b. Form ketersediaan.** Field: Guru, Tanggal (opsional), Hari (opsional), Status Ketersediaan, dan Catatan. Salah satu dari tanggal atau hari harus diisi agar aturan dapat diterapkan.

**c. Prioritas aturan.** Saat scheduler memeriksa kandidat, urutan prioritasnya adalah:
1. Catatan pada **tanggal spesifik** (paling tinggi).
2. Catatan **pola mingguan** (`date` kosong, `weekday` terisi).
3. **Default tersedia** bila tidak ada catatan.

Prioritas ini penting karena catatan tanggal spesifik harus dapat menimpa pola mingguan, misalnya guru yang biasanya tersedia setiap Senin tetapi berhalangan pada Senin tertentu.

> **[Gambar 4.6 — Halaman Ketersediaan Guru]**
> *Placeholder: screenshot daftar ketersediaan dan form penambahan catatan.*

## 4.2.6 Halaman Dataset Historis

Halaman Dataset Historis menampilkan kualitas data latih C4.5 dan menyediakan pengelolaan data.

**a. Kartu ringkasan.** Empat kartu: Total Baris, Kelas Layak, Kelas Tidak Layak, dan Status Validasi (Siap Training / Belum Valid).

**b. Pesan validasi.** Bila dataset belum memenuhi syarat, daftar error ditampilkan merah; peringatan (misalnya baris duplikat atau distribusi kelas tidak seimbang) ditampilkan kuning. Aturan validasi utama: minimal 10 baris, tidak ada atribut kosong, `duty_count_4weeks` berupa bilangan ≥ 0, label hanya “Layak”/“Tidak Layak”, dan kedua kelas harus ada.

**c. Fitur pengelolaan data.**
1. **Import CSV/Excel** dengan opsi “Ganti dataset lama”. Kolom yang diharapkan: `weekday_name`, `availability_status`, `teaching_conflict`, `duty_count_4weeks`, `teacher_active`, `target_label`.
2. **Tambah Manual** melalui form dataset.
3. **Hapus** baris tertentu.
4. Tautan **Training C4.5** menuju halaman model.

**d. Penambahan dataset otomatis dari Generate Jadwal.** Sejak fitur umpan balik dataset diimplementasikan, setiap kali jadwal di-generate, sistem mencatat **seluruh guru aktif yang menjadi kandidat pada setiap hari** ke tabel dataset dengan label yang mengikuti aturan dasar sekolah:

| Kondisi kandidat | Label |
|---|---|
| Guru aktif **dan** tersedia **dan** tidak bentrok mengajar | Layak |
| Salah satu syarat tidak terpenuhi | Tidak Layak |

Label sengaja tidak diambil dari prediksi C4.5 agar dataset tidak “melingkar” ke model yang sedang dilatih. Setiap periode diberi penanda sumber `Generate Jadwal #<id> - <nama periode>`. Saat periode yang sama di-generate ulang, baris dengan penanda tersebut **dihapus lebih dahulu** lalu ditulis ulang, sehingga tidak terjadi duplikasi. Jumlah baris yang ditambahkan/diperbarui juga ditampilkan pada pesan sukses di halaman preview.

> **Catatan navigasi.** Pada versi implementasi ini, halaman Dataset (`/dataset/`) dan Model C4.5 (`/model-c45/`) belum dicantumkan pada sidebar utama. Keduanya diakses melalui URL langsung atau tautan silang yang tersedia pada halaman terkait.

> **[Gambar 4.7 — Halaman Dataset Historis]**
> *Placeholder: screenshot `/dataset/` yang menampilkan kartu ringkasan, status validasi, dan tabel dataset.*

## 4.2.7 Halaman Model C4.5

Halaman ini menjalankan proses training dan menampilkan hasil evaluasi model.

**a. Bagian atas.** Menampilkan jumlah baris dataset beserta jumlah kelas Layak/Tidak Layak. Tombol **Jalankan Training C4.5** dinonaktifkan bila dataset belum valid, dengan pesan “Dataset belum memenuhi syarat training.”

**b. Kartu metrik.** Empat kartu: Accuracy, Precision (Layak), Recall (Layak), dan F1-Score. Nilai ditampilkan dalam persen dan nilai mentah (contoh: `100%` dan `Raw: 1.0`).

**c. Confusion matrix.** Matriks 2×2 aktual vs prediksi dengan sel TP, FN, FP, dan TN, disertai jumlah data uji, metode evaluasi, dan waktu training.

**d. Gain ratio fitur.** Daftar gain ratio pada node akar untuk setiap fitur: `weekday_name`, `availability_status`, `teaching_conflict`, `duty_count_4weeks`, dan `teacher_active`.

**e. Aturan IF–THEN.** Panel gelap berisi aturan hasil ekstraksi pohon, misalnya:

```text
JIKA Ketersediaan = "Tersedia" DAN Bentrok Mengajar = "Bentrok" MAKA Tidak Layak
JIKA Ketersediaan = "Tersedia" DAN Bentrok Mengajar = "Tidak Bentrok"
     DAN Jumlah Piket 4 Minggu <= 4 DAN Status Aktif = "Aktif" MAKA Layak
JIKA Ketersediaan = "Tidak Tersedia" MAKA Tidak Layak
```

Bila belum ada model, halaman menampilkan pesan kosong dan arahan untuk melatih model terlebih dahulu.

> **[Gambar 4.8 — Halaman Model C4.5]**
> *Placeholder: screenshot `/model-c45/` setelah training, memperlihatkan metrik, confusion matrix, gain ratio, dan aturan.*

## 4.2.8 Halaman Generate Jadwal

Halaman Generate Jadwal adalah pintu masuk pembuatan draft jadwal mingguan.

**a. Banner status model.** Bila model valid, banner hijau menampilkan versi model, accuracy, dan jendela fairness. Bila belum ada model, banner kuning menampilkan peringatan dan tautan ke halaman Model C4.5; tombol generate dinonaktifkan.

**b. Form generate.** Field yang tersedia:
1. **Nama Periode** (opsional; bila kosong dibuat otomatis dari rentang tanggal).
2. **Tanggal Mulai** dan **Tanggal Selesai** (default: Senin–Jumat minggu berikutnya).
3. **Pilih Hari Sekolah pada Periode Ini** — grid tanggal yang dibuat dinamis oleh JavaScript berdasarkan rentang tanggal. Hari yang termasuk hari sekolah default (dari Pengaturan) otomatis tercentang; pengguna dapat menyesuaikan.
4. **Izinkan pengulangan guru dalam minggu yang sama** (checkbox fallback).

**c. Validasi.** Form menolak tanggal selesai sebelum tanggal mulai dan rentang lebih dari 14 hari. Di sisi server, sistem juga menolak bila tidak ada satu pun hari sekolah yang dipilih atau bila model C4.5 belum tersedia.

**d. Alur generate.** Setelah form valid, sistem membuat `DutyPeriod` berstatus draft, menjalankan `generate_schedule_for_period()`, mencatat kandidat ke dataset historis, menampilkan pesan sukses berisi jumlah baris dataset, lalu mengalihkan ke halaman Preview. Bila terjadi `ValueError`, periode yang baru dibuat dihapus dan pesan error ditampilkan.

> **[Gambar 4.9 — Halaman Generate Jadwal]**
> *Placeholder: screenshot `/jadwal-piket/` dengan banner model aktif, rentang tanggal, dan grid hari sekolah.*

## 4.2.9 Halaman Preview & Edit Draft

Halaman ini digunakan untuk meninjau, mengubah, mengulang, dan memfinalisasi draft.

**a. Header.** Menampilkan nama periode, badge status (Draft kuning / Final hijau), rentang tanggal, dan jam piket dari Pengaturan.

**b. Tombol aksi.**
1. **Generate Ulang** — menjalankan ulang scheduler untuk periode draft dan memperbarui baris dataset periode tersebut.
2. **Simpan Jadwal Final** — meminta konfirmasi, lalu mengubah status menjadi Final dan mencatat `FinalDutyRecord`.
3. Pada periode Final, tombol berubah menjadi **Export PDF** dan **Export Excel**.

**c. Tabel slot.** Kolom Hari & Tanggal, Guru Bertugas, C4.5/Status, dan Ubah Manual (hanya pada draft). Setiap baris menampilkan:
1. Nama guru atau “Slot Belum Terisi”.
2. Jumlah piket 4 minggu sebelum tanggal tersebut (`fairness_count_snapshot`).
3. Penanda “Edit Manual” bila slot diubah admin.
4. Alasan bila slot kosong atau berstatus peringatan.
5. Badge status: Terisi (hijau), Peringatan Pengulangan (kuning), Belum Terisi (merah).

**d. Ubah manual.** Dropdown berisi guru aktif dan opsi “-- Kosongkan --”. Sistem memvalidasi pilihan terhadap status aktif, ketersediaan, bentrok mengajar, dan klasifikasi C4.5. Pilihan yang melanggar aturan keras ditolak dengan pesan error; pilihan yang hanya menimbulkan peringatan (misalnya sudah bertugas di hari lain pada periode yang sama) disimpan dengan status `warning_repeat`.

**e. Panel fairness.** Menampilkan `hist_count + week_count = total_after` untuk setiap guru aktif, diurutkan dari beban terkecil, sehingga admin dapat menilai pemerataan sebelum memfinalisasi.

> **[Gambar 4.10 — Halaman Preview & Edit Draft]**
> *Placeholder: screenshot `/jadwal-piket/draft/<id>/` pada periode draft, termasuk dropdown ubah manual dan panel fairness.*

## 4.2.10 Halaman Riwayat dan Detail Jadwal

**a. Riwayat Jadwal.** Menampilkan seluruh periode dengan filter status (draft/final) dan rentang tanggal (`date_from`, `date_to`). Kolom: Nama Periode, Rentang, Jumlah Slot, Status, dan Aksi. Pagination 15 baris per halaman. Aksi mengarah ke preview (draft) atau detail (final).

**b. Detail Jadwal Final.** Header menampilkan nama sekolah dari Pengaturan, badge status, rentang periode, jam piket, serta tombol Export PDF/Excel. Tabel menampilkan No, Hari, Tanggal, Guru Bertugas, Kode, dan Status. Guru yang tidak terisi ditampilkan merah.

> **[Gambar 4.11 — Halaman Riwayat Jadwal]**
> *Placeholder: screenshot `/jadwal-piket/riwayat/` dengan filter status dan tabel periode.*

> **[Gambar 4.12 — Halaman Detail Jadwal Final]**
> *Placeholder: screenshot `/jadwal-piket/riwayat/<id>/` untuk periode final.*

## 4.2.11 Halaman Laporan & Export

Halaman Laporan menampilkan daftar **periode final** sebagai sumber ekspor utama. Kolom: Periode, Tanggal, Difinalisasi, dan Export. Setiap baris memiliki tombol **Unduh PDF** dan **Unduh Excel**. Tautan ekspor yang sama juga tersedia pada halaman detail jadwal final.

**a. Berkas PDF.** Dibuat dengan ReportLab ukuran A4, margin 1,8 cm, berisi:
1. Nama sekolah (huruf kapital) dan alamat.
2. Judul “JADWAL PIKET GURU MINGGUAN”.
3. Periode, jam piket, dan status.
4. Tabel No, Hari, Tanggal, Guru Bertugas, Kode, Status/Catatan.
5. Blok tanda tangan “Jakarta, <tanggal akhir periode>” dan “Mengetahui, Koordinator Piket / Waka Kurikulum”.

**b. Berkas Excel.** Dibuat dengan OpenPyXL pada sheet “Jadwal Piket”, berisi nama sekolah, judul, periode/jam/status, lalu tabel 8 kolom: No, Hari, Tanggal, Nama Guru Bertugas, Kode Guru, Klasifikasi C4.5, Status Slot, dan Catatan. Header diberi warna gelap, border tipis, dan lebar kolom yang disesuaikan.

> **[Gambar 4.13 — Halaman Laporan & Export]**
> *Placeholder: screenshot `/laporan/` dengan daftar periode final.*

> **[Gambar 4.14 — Contoh Hasil Export PDF]**
> *Placeholder: screenshot atau lampiran PDF hasil ekspor jadwal final.*

## 4.2.12 Halaman Pengaturan

Halaman Pengaturan mengelola satu baris konfigurasi sekolah (`SchoolSettings.get_solo()`). Field yang tersedia:

**Tabel 4.6 Field pengaturan sekolah**

| Field | Jenis | Default | Pengaruh |
|---|---|---|---|
| Nama Sekolah | teks | SMK Mahadhika 4 Jakarta | Header aplikasi dan laporan PDF/Excel |
| Alamat Sekolah | teks | Jl. Raya Bogor Km. 24, Jakarta Timur | Subjudul laporan PDF |
| Jam Mulai Piket | waktu | 07.00 | Batas awal pengecekan bentrok |
| Jam Selesai Piket | waktu | 15.00 | Batas akhir pengecekan bentrok |
| Jumlah Petugas per Hari | bilangan bulat | 1 | Nilai `required_count` pada slot |
| Jendela Pemerataan (Minggu) | bilangan bulat | 4 | Rentang perhitungan fairness |
| Izinkan Pengulangan Mingguan sebagai Fallback | boolean | tidak aktif | Perilaku default saat kandidat habis |
| Hari Sekolah Default | daftar hari | Senin–Jumat | Centang awal pada form generate |
| Aturan Tie-Breaker | pilihan | Alfabetis Nama Guru (A-Z) | Penentu saat fairness sama |

Hari sekolah ditampilkan sebagai baris checkbox horizontal yang dapat diklik. Tombol **Simpan Pengaturan** menyimpan perubahan dan langsung memengaruhi generate berikutnya.

> **[Gambar 4.15 — Halaman Pengaturan]**
> *Placeholder: screenshot `/pengaturan/` termasuk pilihan hari sekolah default.*

---

# 4.3 Pengujian Sistem

Pengujian dilakukan untuk memastikan implementasi sesuai dengan rancangan pada Bab III dan kebutuhan fungsional pada Bab II. Dua pendekatan digunakan:

1. **White box** — menguji struktur internal fungsi kritis melalui grafik alur, kompleksitas siklomatik, dan jalur independen.
2. **Black box** — menguji perilaku sistem dari sisi masukan–keluaran, baik melalui test client Django (otomatis) maupun skenario antarmuka (manual).

Seluruh pengujian otomatis dijalankan dengan perintah:

```bash
python manage.py test --verbosity 2
```

Hasil eksekusi aktual:

```text
Ran 10 tests in 5.995s

OK
Destroying test database for alias 'default' ...
System check identified no issues (0 silenced).
```

Sepuluh test tersebut tersebar pada tiga modul: `decision_tree/tests.py` (3 test), `reports/tests.py` (3 test), dan `scheduling/tests.py` (4 test). Pemeriksaan konfigurasi `manage.py check` juga tidak menemukan masalah.

## 4.3.1 Pengujian White Box

### a. Metode

White box dilakukan dengan menyusun **grafik alur (flow graph)** dari kode aktual. Setiap `if`, `elif`, `for`, dan `while` dihitung sebagai node keputusan. Kompleksitas siklomatik dihitung dengan:

```text
V(G) = E − N + 2 = P + 1
```

Keterangan:
- `E` = jumlah edge (panah) pada grafik alur,
- `N` = jumlah node,
- `P` = jumlah node keputusan (predikat).

Nilai `V(G)` menyatakan jumlah **jalur independen** minimum yang harus diuji. Node exit virtual ditambahkan bila fungsi memiliki beberapa `return`, sehingga rumus `E − N + 2` tetap konsisten dengan `P + 1`.

Fungsi yang dianalisis dipilih karena merupakan inti keputusan sistem: pemeriksaan ketersediaan, pemeriksaan bentrok, evaluasi kandidat, generate jadwal, dan prediksi pohon C4.5.

### b. `check_teacher_availability()`

Lokasi: `scheduling/services.py` baris 30–48. Fungsi menentukan ketersediaan guru dengan prioritas tanggal spesifik → pola mingguan → default.

**Grafik alur**

```text
N1 [query ketersediaan tanggal spesifik]
             |
N2 <data tanggal ditemukan?>
       ya /            \ tidak
   N3 <unavailable?>      N6 [query pola mingguan]
    ya /      \ tidak            |
  N4 [return  N5 [return     N7 <data mingguan ditemukan?>
   False]      True]          ya /           \ tidak
                          N8 <unavailable?>     N11 [return True default]
                           ya /      \ tidak
                       N9 [return   N10 [return
                        False]       True]

N12 = node exit virtual (dilewati oleh N4, N5, N9, N10, N11)
```

**Perhitungan:** `N = 12`, `E = 15`, sehingga `V(G) = 15 − 12 + 2 = 5`.

**Tabel 4.7 Jalur independen `check_teacher_availability()`**

| Jalur | Rute node | Kondisi | Ekspektasi | Cakupan |
|---|---|---|---|---|
| J1 | N1–N2–N3–N4 | Ada catatan tanggal spesifik, status tidak tersedia | `(False, catatan)` | `test_generate_records_candidates_to_training_dataset` |
| J2 | N1–N2–N3–N5 | Ada catatan tanggal spesifik, status tersedia | `(True, "Tersedia (tanggal spesifik)")` | ☐ manual |
| J3 | N1–N2–N6–N7–N8–N9 | Tidak ada catatan tanggal, pola mingguan tidak tersedia | `(False, catatan mingguan)` | `test_unfilled_when_candidates_insufficient_and_fallback` |
| J4 | N1–N2–N6–N7–N8–N10 | Tidak ada catatan tanggal, pola mingguan tersedia | `(True, "Tersedia (pola mingguan)")` | ☐ manual |
| J5 | N1–N2–N6–N7–N11 | Tidak ada catatan tanggal maupun mingguan | `(True, "Tersedia (default)")` | `test_fairness_and_constraints` |

### c. `check_teaching_conflict()`

Lokasi: `scheduling/services.py` baris 51–66. Fungsi memeriksa irisan interval jadwal mengajar dengan jam piket.

**Grafik alur**

```text
N1 [query jadwal mengajar guru]
             |
N2 <ada jadwal berikutnya?> --tidak--> N5 [return False]
       | ya
N3 <start < duty_end DAN end > duty_start?>
       | ya                         | tidak
N4 [return True, detail bentrok]    +--> kembali ke N2 (iterasi)

N6 = node exit virtual
```

**Perhitungan:** `N = 6`, `E = 7`, sehingga `V(G) = 7 − 6 + 2 = 3`.

**Tabel 4.8 Jalur independen `check_teaching_conflict()`**

| Jalur | Rute node | Kondisi | Ekspektasi | Cakupan |
|---|---|---|---|---|
| J1 | N1–N2–N5 | Tidak ada jadwal mengajar | `(False, '')` | `test_fairness_and_constraints` |
| J2 | N1–N2–N3–N2–N5 | Ada jadwal tetapi tidak beririsan | `(False, '')` | ☐ manual (batas waktu) |
| J3 | N1–N2–N3–N4 | Ada jadwal yang beririsan | `(True, detail bentrok)` | `test_manual_override_validation_and_finalize` |

Kasus batas yang perlu diuji manual: jadwal mengajar berakhir tepat pada `duty_start_time` dan jadwal dimulai tepat pada `duty_end_time`. Keduanya harus menghasilkan `False` karena perbandingan memakai `<` dan `>` (bukan `<=`/`>=`).

### d. `evaluate_candidate()`

Lokasi: `scheduling/services.py` baris 89–146. Fungsi ini menggabungkan status aktif, ketersediaan, bentrok, fairness, dan klasifikasi C4.5.

**Grafik alur (ringkas)**

```text
N1 [reasons = []]
   |
N2 <guru aktif?> --tidak--> N3 [tambah alasan nonaktif] --> N4
   | ya
N4 [cek ketersediaan] --> N5 <tersedia?> --tidak--> N6 [tambah catatan] --> N7
   | ya
N7 [cek bentrok] --> N8 <bentrok?> --tidak--> N10
   | ya
N9 [tambah alasan bentrok] --> N10 [hitung fairness]
   |
N10 --> N11 [bentuk fitur] --> N12 [klasifikasi C4.5]
   |
N13 <label = Layak?> --tidak--> N14 [tambah alasan C4.5] --> N15
   | ya
N15 [hitung is_eligible] --> N16 [return CandidateEvaluation] --> N17 [exit]
```

**Perhitungan:** `N = 17`, `E = 20`, sehingga `V(G) = 20 − 17 + 2 = 5`.

**Tabel 4.9 Jalur independen `evaluate_candidate()`**

| Jalur | Variasi kondisi | Nilai `is_eligible` | Cakupan |
|---|---|---|---|
| J1 | Aktif, tersedia, tidak bentrok, C4.5 Layak | `True` | Seluruh test generate |
| J2 | Guru nonaktif (kondisi lain normal) | `False` | ☐ manual (guru nonaktif tidak masuk kandidat generate) |
| J3 | Tidak tersedia | `False` | `test_unfilled_when_candidates_insufficient_and_fallback` |
| J4 | Bentrok mengajar | `False` | `test_manual_override_validation_and_finalize` |
| J5 | C4.5 memberi label Tidak Layak | `False` | ☐ manual (kombinasi fitur khusus) |

Perlu dicatat bahwa fungsi ini **tidak melakukan early return**; semua pemeriksaan tetap dijalankan agar daftar `rejection_reasons` lengkap. Karena itu, jalur J2–J5 tetap melewati node pemeriksaan berikutnya.

### e. `generate_schedule_for_period()`

Lokasi: `scheduling/services.py` baris 223–319. Ini adalah fungsi inti scheduler.

**Tabel 4.10 Node keputusan `generate_schedule_for_period()`**

| Kode | Predikat | Cabang benar | Cabang salah |
|---|---|---|---|
| P1 | `period.status == 'final'` | `raise ValueError` | lanjut |
| P2 | `not model_run` | `raise ValueError` | lanjut |
| P3 | `allow_repeat_fallback is None` | ambil nilai dari Pengaturan | pakai nilai parameter |
| P4 | `for target_date in selected_dates` | masuk iterasi | keluar loop |
| P5 | `if fresh_eligible` | pilih kandidat baru | cek P6 |
| P6 | `elif eligible and allow_repeat_fallback` | pilih kandidat berulang (`warning_repeat`) | slot `unfilled` |
| P7 | `if chosen` | buat slot terisi | buat slot kosong |

**Perhitungan:** `P = 7`, sehingga `V(G) = 7 + 1 = 8`.

**Tabel 4.11 Jalur independen `generate_schedule_for_period()`**

| Jalur | Skenario | Ekspektasi | Cakupan |
|---|---|---|---|
| J1 | Periode sudah final | `ValueError` “Periode yang sudah Final…” | ☐ manual |
| J2 | Model C4.5 tidak tersedia | `ValueError` “Model C4.5 belum tersedia…” | ☐ manual |
| J3 | `allow_repeat_fallback=None`, ada kandidat baru | Fallback diambil dari Pengaturan; slot `filled` | `test_manual_override_validation_and_finalize` |
| J4 | Fallback eksplisit, ada kandidat baru | Slot `filled` sesuai fairness | `test_fairness_and_constraints` |
| J5 | Tidak ada kandidat baru, fallback aktif | Slot `warning_repeat` | `test_unfilled_when_candidates_insufficient_and_fallback` (generate kedua) |
| J6 | Tidak ada kandidat baru, fallback nonaktif | Slot `unfilled` + alasan | `test_unfilled_when_candidates_insufficient_and_fallback` (generate pertama) |
| J7 | `selected_school_days` kosong | Loop tidak berjalan; tidak ada slot | ☐ manual |
| J8 | Dua tanggal; tanggal kedua tidak punya kandidat baru | Iterasi kedua masuk P6/P7; slot repeat atau kosong | `test_unfilled_when_candidates_insufficient_and_fallback` |

Jalur J3 dan J4 berbeda pada cara nilai `allow_repeat_fallback` diperoleh, sedangkan J5 dan J6 membuktikan percabangan `elif` saat kandidat baru habis. Jalur J8 memastikan edge kembali loop (`N21/N22 → P4`) berfungsi dan keputusan pada iterasi berikutnya tidak memakai guru yang sudah bertugas.

### f. `predict_one()`

Lokasi: `decision_tree/c45.py` baris 269–292. Fungsi menelusuri pohon C4.5 untuk satu sampel.

**Grafik alur**

```text
N1 [node = tree]
   |
N2 <node bertipe "node"?> --tidak--> N12 [return label]
   | ya
N3 [ambil feature, split_type, children]
   |
N4 <split numerik?> --tidak--> N8 [ambil nilai kategorikal]
   | ya                              |
N5 <branch ada di children?>      N9 <nilai ada di children?>
   | ya        | tidak               | ya        | tidak
N6 [node=child] N7 [return majority] N10 [node=child] N11 [return majority]
   |                                   |
   +----------> N2 (loop) <------------+

N12 --> N13 [exit]
```

**Perhitungan:** `N = 13`, `E = 16`, sehingga `V(G) = 16 − 13 + 2 = 5`.

**Tabel 4.12 Jalur independen `predict_one()`**

| Jalur | Kondisi | Ekspektasi | Cakupan |
|---|---|---|---|
| J1 | Pohon langsung berupa leaf | Label leaf | ☐ manual |
| J2 | Split numerik, cabang ditemukan | Menelusuri child sampai leaf | ☐ manual |
| J3 | Split numerik, cabang tidak ditemukan | `majority_label` node | ☐ manual |
| J4 | Split kategorikal, nilai ditemukan | Menelusuri child sampai leaf | `test_validate_and_train_c45` |
| J5 | Split kategorikal, nilai tidak ditemukan | `majority_label` node | ☐ manual |

### g. Fungsi C4.5 lainnya

Dua fungsi penting pada `decision_tree/c45.py` dianalisis secara ringkas karena struktur rekursifnya panjang:

**Tabel 4.13 Kompleksitas fungsi C4.5**

| Fungsi | Predikat utama | `V(G)` | Bukti pengujian |
|---|---|---|---|
| `entropy()` | total = 0; loop label; probabilitas > 0 | 4 | `test_entropy_pure_and_balanced` |
| `extract_rules()` | pohon kosong; leaf; loop children; split numerik | 5 | `test_extract_rules` |
| `build_c45_tree()` | fitur None; label homogen; fitur habis/kedalaman/sampel; loop fitur; fitur numerik; dua kondisi pemilihan split; tidak ada split valid; split numerik; dua loop pembentukan cabang | 12 | `test_validate_and_train_c45`, `test_extract_rules` |

Untuk `build_c45_tree()`, 12 jalur basis mencakup: (1) `features=None`, (2) semua label sama, (3) fitur habis, (4) kedalaman maksimal, (5) sampel < 2, (6) iterasi fitur kategorikal tidak lebih baik, (7) iterasi fitur numerik tidak lebih baik, (8) split numerik terpilih, (9) split kategorikal terpilih, (10) tidak ada split valid, (11) rekursi cabang numerik, dan (12) rekursi cabang kategorikal.

### h. Hasil training dan metrik model

Selain pengujian struktur, kualitas model diverifikasi melalui training aktual. Model terakhir yang tersimpan berstatus `valid` dengan detail berikut.

**Tabel 4.14 Hasil training model C4.5 aktual**

| Parameter | Nilai |
|---|---|
| Versi model | v1.1 |
| Jumlah data | 60 baris (Layak 30, Tidak Layak 30) |
| Data latih / uji | 48 / 12 |
| Metode evaluasi | Holdout 80/20 Stratified (seed=42) |
| Waktu training | 26 November 2026, 16.45 WIB |
| Accuracy | 1,0000 |
| Precision (Layak) | 1,0000 |
| Recall (Layak) | 1,0000 |
| F1-Score | 1,0000 |
| Confusion matrix | TP=6, FP=0, FN=0, TN=6 |

**Tabel 4.15 Gain ratio pada node akar**

| Fitur | Gain Ratio |
|---|---|
| `weekday_name` | 0,0000 |
| `availability_status` | 0,2936 |
| `teaching_conflict` | 0,2936 |
| `duty_count_4weeks` | 0,2146 |
| `teacher_active` | 0,2146 |

Atribut `weekday_name` memperoleh gain ratio 0 karena label pada dataset yang dihasilkan aturan tidak bergantung pada hari. Atribut ketersediaan dan bentrok menjadi pemisah terkuat, diikuti status aktif dan jumlah piket. Pohon yang terbentuk menghasilkan lima aturan, antara lain:

```text
JIKA Ketersediaan = "Tersedia" DAN Bentrok Mengajar = "Bentrok" MAKA Tidak Layak
JIKA Ketersediaan = "Tersedia" DAN Bentrok Mengajar = "Tidak Bentrok"
     DAN Jumlah Piket 4 Minggu <= 4 DAN Status Aktif = "Aktif" MAKA Layak
JIKA Ketersediaan = "Tidak Tersedia" MAKA Tidak Layak
```

> **Catatan pembahasan.** Nilai accuracy 1,0 pada data uji perlu dibaca secara hati-hati. Dataset dibentuk dari aturan dasar sekolah dan berjumlah kecil (60 baris), sehingga pola label sangat bersih dan mudah dipisahkan pohon. Angka ini menunjukkan model **konsisten dengan aturan pelabelan**, bukan bukti bahwa model akan sempurna pada data sekolah nyata yang lebih bervariasi. Pada data nyata, dibutuhkan lebih banyak contoh kasus ambang (misalnya guru dengan banyak piket tetapi tetap tersedia) agar evaluasi generalization lebih bermakna.

**Rekapitulasi white box.** Seluruh jalur independen pada lima fungsi utama berhasil ditelusuri dan tidak ditemukan node yang tidak dapat dicapai (*unreachable*) maupun edge menggantung. Sepuluh unit test otomatis lulus tanpa kegagalan. Jalur yang ditandai `☐ manual` tetap dapat diverifikasi melalui skenario black box pada subbab berikutnya.

## 4.3.2 Pengujian Black Box

### a. Metode

Pengujian black box dilakukan tanpa melihat struktur internal kode. Dua teknik dipakai:

1. **Equivalence partitioning** — membagi masukan menjadi kelas valid dan tidak valid (misalnya jumlah dataset < 10 vs ≥ 10, guru aktif vs nonaktif).
2. **Boundary value analysis** — menguji nilai batas (rentang periode 14 hari, jam bentrok tepat di batas, pagination 15 baris, minimal 10 baris dataset).

Pengujian otomatis menggunakan **Django test client** yang mengirim HTTP request dan memeriksa status code, content type, isi respons, serta state basis data. Pengujian manual dilakukan melalui browser untuk memverifikasi tampilan, pesan, dan interaksi yang tidak tercakup test otomatis.

### b. Hasil pengujian otomatis

**Tabel 4.16 Hasil pengujian otomatis (10 test)**

| No | Nama test | Modul | Masukan / Skenario | Hasil yang Diharapkan | Status |
|---|---|---|---|---|---|
| 1 | `test_requires_login` | reports | GET `/` tanpa sesi login | HTTP 302 ke `/login/` | ✓ |
| 2 | `test_export_pdf_and_excel` | reports | GET export PDF & Excel periode final | PDF 200, `application/pdf`, diawali `%PDF`; XLSX 200, `spreadsheetml`, diawali `PK` | ✓ |
| 3 | `test_teacher_search_and_az_order` | reports | Dua guru; GET daftar; GET `?q=Dewi` | Urutan A–Z (Abdurrahman lalu Dewi); pencarian menghasilkan 1 baris | ✓ |
| 4 | `test_entropy_pure_and_balanced` | decision_tree | `entropy(['Layak','Layak'])` dan `entropy(['Layak','Tidak Layak'])` | 0,0 dan 1,0 | ✓ |
| 5 | `test_validate_and_train_c45` | decision_tree | 30 baris dataset; training; prediksi dua sampel | Dataset valid; model valid; accuracy ≥ 0,8; confusion matrix memiliki TP; prediksi Layak/Tidak Layak benar | ✓ |
| 6 | `test_extract_rules` | decision_tree | Pohon dari 2 sampel | 2 aturan IF–THEN | ✓ |
| 7 | `test_fairness_and_constraints` | scheduling | Guru A memiliki 2 piket, guru B 0; periode 2 hari | Hari pertama guru B, hari kedua guru A (tidak ada pengulangan) | ✓ |
| 8 | `test_unfilled_when_candidates_insufficient_and_fallback` | scheduling | Satu guru tidak tersedia 3 hari; fallback nonaktif lalu aktif | Hari kedua `unfilled` dengan alasan “Kandidat tidak mencukupi”; setelah fallback aktif menjadi `warning_repeat` | ✓ |
| 9 | `test_manual_override_validation_and_finalize` | scheduling | Guru B bentrok mengajar 08.00–10.00; validasi manual; finalisasi | Validasi manual gagal dengan peringatan “Bentrok mengajar”; periode menjadi `final`; 1 `FinalDutyRecord` | ✓ |
| 10 | `test_generate_records_candidates_to_training_dataset` | scheduling | 2 guru aktif × 2 hari; satu guru tidak tersedia pada hari pertama; generate ulang | 4 baris dataset; 3 berlabel Layak; generate ulang tetap 4 baris (replace, bukan duplikasi) | ✓ |

Seluruh 10 test berstatus **lulus** dalam waktu 5,995 detik. Tidak ada test yang gagal, error, maupun dilewati.

### c. Skenario pengujian manual antarmuka

Tabel berikut disusun per modul untuk melengkapi pengujian otomatis. Kolom Status diisi `✓` bila hasil sesuai harapan, atau catatan temuan bila tidak sesuai.

**Tabel 4.17 Skenario pengujian manual**

| No | Modul | Skenario | Hasil yang Diharapkan | Status |
|---|---|---|---|---|
| 1 | Login | Submit username/password kosong | Pesan validasi pada field, tetap di halaman login | ☐ |
| 2 | Login | Password salah | Pesan “Username atau password salah”, tidak masuk | ☐ |
| 3 | Login | Kredensial benar | Dialihkan ke Dashboard | ☐ |
| 4 | Login | Akses URL halaman tanpa login | Dialihkan ke `/login/?next=...` | ✓ (otomatis, HTTP) |
| 5 | Data Guru | Tambah guru dengan nama yang sudah ada | Ditolak, pesan nama sudah terdaftar | ☐ |
| 6 | Data Guru | Tambah guru dengan kode yang sudah ada | Ditolak, pesan kode unik | ☐ |
| 7 | Data Guru | Cari kata kunci yang tidak ada | Tabel kosong dengan pesan “tidak ditemukan” | ☐ |
| 8 | Data Guru | Filter nonaktif | Hanya guru nonaktif yang tampil | ☐ |
| 9 | Data Guru | Pagination 16 data | Halaman 1 berisi 15 baris, halaman 2 berisi 1 baris | ☐ |
| 10 | Jadwal Mengajar | Tambah jadwal 08.00–10.00 (piket 07.00–15.00) | Tersimpan; kandidat dianggap bentrok saat generate | ✓ (otomatis, level service) |
| 11 | Jadwal Mengajar | Jadwal berakhir tepat 07.00 | Tidak dianggap bentrok | ☐ |
| 12 | Jadwal Mengajar | Jadwal mulai tepat 15.00 | Tidak dianggap bentrok | ☐ |
| 13 | Ketersediaan | Catatan tanggal spesifik “Tidak Tersedia” | Guru tidak dipilih pada tanggal itu | ✓ (otomatis, level service) |
| 14 | Ketersediaan | Pola mingguan “Tidak Tersedia” | Guru tidak dipilih pada semua tanggal dengan hari tersebut | ✓ (otomatis, level service) |
| 15 | Ketersediaan | Tidak ada catatan | Guru dianggap tersedia (default) | ✓ (otomatis, level service) |
| 16 | Dataset | Dataset 9 baris | Status “Belum Valid”, error minimal 10 baris | ☐ |
| 17 | Dataset | Dataset hanya satu kelas | Status “Belum Valid”, error kedua kelas wajib ada | ☐ |
| 18 | Dataset | Dua baris identik | Peringatan baris duplikat, dataset tetap dapat dilatih | ☐ |
| 19 | Dataset | Import CSV dengan opsi ganti dataset | Dataset lama diganti seluruhnya | ☐ |
| 20 | Dataset | Import CSV tanpa opsi ganti | Data ditambahkan ke dataset lama | ☐ |
| 21 | Dataset | Generate 2 guru × 2 hari | Bertambah 4 baris berlabel aturan dasar | ✓ (otomatis, level service) |
| 22 | Dataset | Generate ulang periode yang sama | Jumlah baris periode tetap, tidak bertambah | ✓ (otomatis, level service) |
| 23 | Model C4.5 | Training dengan dataset valid | Model `valid`, metrik dan aturan tampil | ✓ (otomatis, level service) |
| 24 | Model C4.5 | Training dengan dataset tidak valid | Tombol nonaktif / pesan dataset belum memenuhi syarat | ☐ |
| 25 | Generate | Model belum ada | Banner peringatan, tombol generate nonaktif | ☐ |
| 26 | Generate | Tanggal selesai sebelum tanggal mulai | Pesan “Tanggal selesai harus sama dengan atau setelah tanggal mulai” | ☐ |
| 27 | Generate | Selisih tanggal > 14 hari (mis. 1–16 Desember) | Pesan “Rentang periode maksimal 14 hari” | ☐ |
| 28 | Generate | Tidak memilih satu pun hari sekolah | Pesan “Pilih minimal satu hari sekolah…” | ☐ |
| 29 | Generate | Kandidat kurang, fallback nonaktif | Slot `unfilled` + alasan kandidat tidak mencukupi | ✓ (otomatis, level service) |
| 30 | Generate | Kandidat kurang, fallback aktif | Slot `warning_repeat` | ✓ (otomatis, level service) |
| 31 | Preview | Ubah manual ke guru yang bentrok | Ditolak dengan pesan error | ✓ (otomatis, level service) |
| 32 | Preview | Kosongkan slot manual | Slot menjadi `unfilled` dengan alasan dikosongkan admin | ☐ |
| 33 | Preview | Generate ulang draft | Slot diperbarui, pesan jumlah baris dataset diperbarui | ✓ (otomatis, level service) |
| 34 | Preview | Finalisasi draft | Status menjadi Final, tombol berubah menjadi Export | ✓ (otomatis, level service) |
| 35 | Preview | Generate ulang periode final | Ditolak dengan pesan jadwal final tidak dapat di-generate ulang | ☐ |
| 36 | Finalisasi | Finalisasi periode dengan rentang yang sudah final | Ditolak dengan pesan periode final sudah ada | ☐ |
| 37 | Export | Unduh PDF | Berkas `.pdf` terbuka, header sekolah dan tabel tampil | ✓ (otomatis, HTTP + isi berkas) |
| 38 | Export | Unduh Excel | Berkas `.xlsx` terbuka, 8 kolom dan header berwarna | ✓ (otomatis, HTTP + isi berkas) |
| 39 | Pengaturan | Ubah jam piket lalu generate | Pengecekan bentrok mengikuti jam baru | ☐ |
| 40 | Pengaturan | Ubah hari sekolah default | Form generate otomatis mencentang hari baru | ☐ |

### d. Pembahasan hasil pengujian

1. **Autentikasi.** Seluruh halaman fungsional dilindungi `@login_required`. Pengujian otomatis membuktikan akses tanpa sesi menghasilkan redirect 302 ke halaman login.
2. **Penjadwalan.** Pengujian membuktikan tiga perilaku utama: pemerataan beban (guru dengan piket lebih sedikit diprioritaskan), larangan pengulangan dalam periode yang sama, dan fallback yang eksplisit. Alasan slot kosong juga terisi otomatis sehingga admin dapat memahami penyebabnya.
3. **Validasi manual.** Pilihan admin terhadap guru yang bentrok ditolak, sedangkan pilihan yang hanya menimbulkan peringatan tetap disimpan dengan status `warning_repeat`. Finalisasi mencatat `FinalDutyRecord` yang menjadi dasar perhitungan fairness periode berikutnya.
4. **Dataset umpan balik.** Generate jadwal menambah 4 baris untuk 2 guru × 2 hari, dan generate ulang tidak menduplikasi baris. Ini membuktikan mekanisme `source_file` sebagai penanda periode bekerja sebagai kunci penggantian.
5. **C4.5.** Training, prediksi, ekstraksi aturan, dan metrik evaluasi berjalan. Model aktual v1.1 mencapai accuracy 1,0 pada 12 data uji dengan confusion matrix TP=6, TN=6. Seperti dijelaskan pada 4.3.1, angka ini mencerminkan dataset yang bersih dan kecil, bukan jaminan performa pada data nyata.
6. **Export.** PDF dan Excel dihasilkan dengan status 200 dan *magic bytes* yang benar (`%PDF` dan `PK`), serta content type yang sesuai. Ini memastikan berkas benar-benar terbentuk, bukan sekadar respons HTML.

**Kesimpulan pengujian.** Sebanyak 10 pengujian otomatis lulus tanpa kegagalan, mencakup autentikasi, penjadwalan, dataset, C4.5, dan export. Skenario manual yang ditandai `☐` perlu diselesaikan dan dilampirkan screenshot-nya sebagai bukti pada laporan skripsi. Tidak ditemukan kesalahan fungsional pada cakupan yang diuji; temuan yang mungkin muncul pada pengujian manual dapat dicatat sebagai bahan penyempurnaan antarmuka, bukan perubahan logika inti.
