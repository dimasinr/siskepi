# BAB III — ANALISA DAN PERANCANGAN

> **Catatan penggunaan dokumen ini**
> Dokumen ini adalah *draft bantu penulisan* Bab III, dimulai dari subbab **3.2** karena **3.1 Analisa Sistem** sudah disusun terpisah.
> Diagram disajikan dalam bentuk kode **Mermaid** dan **PlantUML** agar mudah dirender/digambar ulang (draw.io, StarUML, PlantUML). Wireframe disajikan sebagai **ASCII**.
> Placeholder bertanda `[ ... ]` wajib diganti dengan data aktual (mis. hasil training, nama sekolah, screenshot).
> Seluruh nama tabel, field, dan alur pada dokumen ini mengacu pada implementasi nyata proyek Django **SISKEPI** di folder ini.

---

## Pemetaan Bab ke Kode Implementasi

| Subbab | Sumber utama di proyek |
|---|---|
| 3.2 Perancangan Basis Data | `*/models.py` (accounts, teachers, teaching_schedules, availability, historical_data, decision_tree, scheduling) |
| 3.3 Perancangan UML | `*/urls.py`, `*/views.py`, `*/services.py`, `decision_tree/c45.py` |
| 3.4 Implementasi Metode | `decision_tree/c45.py`, `decision_tree/services.py`, `scheduling/services.py` |
| 3.5 Perancangan Antarmuka | `templates/**/*.html`, `templates/base.html` |

---

# 3.2 Perancangan Basis Data

Perancangan basis data dilakukan untuk memetakan kebutuhan data sistem ke dalam struktur tabel relasional. Sistem menggunakan **Django ORM** dengan basis data pengembangan **SQLite**, sedangkan rancangan fisik pada dokumen ini ditulis dengan tipe data umum **MySQL 8** agar mudah diimplementasikan pada lingkungan produksi.

Entitas utama yang teridentifikasi dari implementasi:

1. **Guru** — master data guru.
2. **Jadwal Mengajar** — jadwal mengajar guru untuk pengecekan bentrok.
3. **Ketersediaan Guru** — status tersedia/tidak tersedia per tanggal atau per hari mingguan.
4. **Dataset Latih** — data historis berlabel untuk training C4.5.
5. **Riwayat Training** — metadata dan hasil evaluasi model C4.5.
6. **Periode Piket** — periode penjadwalan mingguan.
7. **Slot Piket** — slot harian hasil generate di dalam periode.
8. **Riwayat Piket Final** — histori piket final untuk perhitungan fairness.
9. **Pengaturan Sekolah** — konfigurasi tunggal (singleton) parameter sistem.
10. **Pengguna** — akun admin (memanfaatkan model autentikasi bawaan Django).

## 3.2.1 Entity Relationship Diagram (ERD)

ERD menggambarkan entitas beserta atribut dan relasi antarentitas. Relasi yang muncul seluruhnya berjenis **satu-ke-banyak (1:N)**; tidak terdapat relasi banyak-ke-banyak (M:N). Beberapa foreign key bersifat **opsional (nullable)** karena histori harus tetap tersimpan walaupun data induk dihapus.

### Diagram ERD (Mermaid)

```mermaid
erDiagram
    GURU ||--o{ JADWAL_MENGAJAR : "memiliki"
    GURU ||--o{ KETERSEDIAAN_GURU : "memiliki"
    GURU |o--o{ SLOT_PIKET : "ditugaskan (opsional)"
    PERIODE_PIKET ||--o{ SLOT_PIKET : "berisi"
    GURU |o--o{ RIWAYAT_PIKET_FINAL : "tercatat (opsional)"
    PERIODE_PIKET |o--o{ RIWAYAT_PIKET_FINAL : "menghasilkan (opsional)"

    GURU {
        bigint id_guru PK
        varchar kode_guru "unik, opsional"
        varchar nama_lengkap
        varchar nip
        varchar mata_pelajaran
        varchar no_telepon
        boolean status_aktif
        datetime created_at
        datetime updated_at
    }

    JADWAL_MENGAJAR {
        bigint id_jadwal PK
        bigint id_guru FK
        int hari "0=Senin .. 6=Minggu, nullable"
        date tanggal_spesifik "nullable"
        time jam_mulai
        time jam_selesai
        varchar mata_pelajaran
        varchar kelas
        text catatan
        datetime created_at
    }

    KETERSEDIAAN_GURU {
        bigint id_ketersediaan PK
        bigint id_guru FK
        date tanggal "nullable"
        int hari "nullable"
        varchar status_ketersediaan "available/unavailable"
        text catatan
        datetime updated_at
    }

    SLOT_PIKET {
        bigint id_slot PK
        bigint id_periode FK
        bigint id_guru FK "nullable"
        date tanggal_piket
        int hari
        int jumlah_dibutuhkan
        varchar hasil_klasifikasi "Layak/Tidak Layak"
        varchar status_slot "filled/unfilled/warning_repeat"
        text alasan
        int snapshot_jumlah_piket
        boolean override_manual
    }

    PERIODE_PIKET {
        bigint id_periode PK
        varchar nama
        date tanggal_mulai
        date tanggal_selesai
        json hari_sekolah_terpilih
        varchar status "draft/final"
        datetime created_at
        datetime finalized_at "nullable"
    }

    RIWAYAT_PIKET_FINAL {
        bigint id_riwayat PK
        bigint id_periode FK "nullable"
        bigint id_guru FK "nullable"
        varchar nama_guru_snapshot
        date tanggal_piket
        int hari
        varchar sumber "final_schedule/historical_import"
        datetime created_at
    }

    DATASET_LATIH {
        bigint id_dataset PK
        varchar hari
        varchar status_ketersediaan
        varchar bentrok_mengajar
        int jumlah_piket_4minggu
        varchar status_aktif_guru
        varchar label_kelayakan "Layak/Tidak Layak"
        varchar sumber_file
        datetime imported_at
    }

    RIWAYAT_TRAINING {
        bigint id_training PK
        varchar versi
        datetime tanggal_training
        int jumlah_dataset
        int jumlah_latih
        int jumlah_uji
        varchar metode_evaluasi
        double accuracy
        double precision
        double recall
        double f1_score
        json confusion_matrix
        json pohon_json
        text aturan_text
        json gain_ratio_json
        varchar status_model "valid/invalid"
        text catatan
    }

    PENGATURAN_SEKOLAH {
        bigint id_pengaturan PK
        varchar nama_sekolah
        varchar alamat_sekolah
        time jam_mulai_piket
        time jam_selesai_piket
        int jumlah_petugas_default
        int jendela_pemerataan_minggu
        boolean izin_pengulangan_mingguan
        json hari_sekolah_default
        varchar aturan_tie_breaker
        datetime updated_at
    }

    PENGGUNA {
        bigint id_user PK
        varchar username "unik"
        varchar password "hash"
        varchar email
        boolean is_staff
        boolean is_superuser
        boolean is_active
        datetime date_joined
        datetime last_login "nullable"
    }
```

> **Catatan ERD:** `DATASET_LATIH`, `RIWAYAT_TRAINING`, `PENGATURAN_SEKOLAH`, dan `PENGGUNA` tidak memiliki foreign key ke entitas lain. `RIWAYAT_TRAINING` secara **logis** bergantung pada `DATASET_LATIH`, tetapi keterkaitannya disimpan sebagai *snapshot* jumlah data dan tidak diikat dengan foreign key agar riwayat training tetap utuh meskipun dataset berubah.

### Tabel Relasi dan Kardinalitas

| No | Entitas Induk | Entitas Anak | Kardinalitas | Foreign Key | Aturan Hapus | Keterangan |
|---|---|---|---|---|---|---|
| 1 | GURU | JADWAL_MENGAJAR | 1 : N | `id_guru` | CASCADE | Satu guru dapat memiliki banyak jadwal mengajar. |
| 2 | GURU | KETERSEDIAAN_GURU | 1 : N | `id_guru` | CASCADE | Satu guru dapat memiliki banyak catatan ketersediaan. |
| 3 | PERIODE_PIKET | SLOT_PIKET | 1 : N | `id_periode` | CASCADE | Satu periode berisi banyak slot harian. |
| 4 | GURU | SLOT_PIKET | 1 : N (opsional) | `id_guru` | SET NULL | Slot boleh kosong; guru yang dihapus tidak menghapus slot. |
| 5 | PERIODE_PIKET | RIWAYAT_PIKET_FINAL | 1 : N (opsional) | `id_periode` | SET NULL | Histori tetap ada walau periode dihapus. |
| 6 | GURU | RIWAYAT_PIKET_FINAL | 1 : N (opsional) | `id_guru` | SET NULL | Nama guru disimpan sebagai snapshot. |

## 3.2.2 Transformasi ERD ke LRS

Transformasi mengikuti aturan pemetaan relasional:

1. Setiap entitas kuat menjadi satu tabel.
2. Relasi **1:N** dipetakan dengan menempatkan **primary key entitas sisi “1”** sebagai **foreign key** pada tabel sisi “N”.
3. Relasi **opsional** menghasilkan foreign key yang **boleh NULL** dengan aturan `ON DELETE SET NULL`.
4. Atribut bernilai banyak (multivalue) pada implementasi disimpan sebagai **JSON** (`hari_sekolah_terpilih`, `hari_sekolah_default`). Alternatif ternormalisasi disajikan pada catatan di bawah.
5. Tidak ada relasi M:N sehingga tidak diperlukan tabel penghubung.

### Skema Relasional (LRS)

Keterangan: **tebal** = primary key, *miring* = foreign key.

```
PENGGUNA(**id_user**, username, password, email, first_name, last_name,
          is_staff, is_superuser, is_active, date_joined, last_login)

PENGATURAN_SEKOLAH(**id_pengaturan**, nama_sekolah, alamat_sekolah,
          jam_mulai_piket, jam_selesai_piket, jumlah_petugas_default,
          jendela_pemerataan_minggu, izin_pengulangan_mingguan,
          hari_sekolah_default, aturan_tie_breaker, updated_at)

GURU(**id_guru**, kode_guru, nama_lengkap, nip, mata_pelajaran,
     no_telepon, status_aktif, created_at, updated_at)

JADWAL_MENGAJAR(**id_jadwal**, *id_guru*, hari, tanggal_spesifik,
     jam_mulai, jam_selesai, mata_pelajaran, kelas, catatan, created_at)

KETERSEDIAAN_GURU(**id_ketersediaan**, *id_guru*, tanggal, hari,
     status_ketersediaan, catatan, updated_at)

DATASET_LATIH(**id_dataset**, hari, status_ketersediaan, bentrok_mengajar,
     jumlah_piket_4minggu, status_aktif_guru, label_kelayakan,
     sumber_file, imported_at)

RIWAYAT_TRAINING(**id_training**, versi, tanggal_training, jumlah_dataset,
     jumlah_latih, jumlah_uji, metode_evaluasi, accuracy, precision,
     recall, f1_score, confusion_matrix, pohon_json, aturan_text,
     gain_ratio_json, status_model, catatan)

PERIODE_PIKET(**id_periode**, nama, tanggal_mulai, tanggal_selesai,
     hari_sekolah_terpilih, status, created_at, finalized_at)

SLOT_PIKET(**id_slot**, *id_periode*, *id_guru*, tanggal_piket, hari,
     jumlah_dibutuhkan, hasil_klasifikasi, status_slot, alasan,
     snapshot_jumlah_piket, override_manual)

RIWAYAT_PIKET_FINAL(**id_riwayat**, *id_periode*, *id_guru*,
     nama_guru_snapshot, tanggal_piket, hari, sumber, created_at)
```

### Catatan Normalisasi

- `hari_sekolah_terpilih` (daftar tanggal ISO) dan `hari_sekolah_default` (daftar angka hari) disimpan sebagai JSON agar fleksibel. Jika dosen pembimbing mensyaratkan bentuk **1NF penuh**, keduanya dapat dinormalisasi menjadi:
  - `PERIODE_HARI(id_periode, tanggal)` dengan PK gabungan `(id_periode, tanggal)`.
  - `PENGATURAN_HARI_DEFAULT(id_pengaturan, hari)`.
- `confusion_matrix`, `pohon_json`, dan `gain_ratio_json` disimpan sebagai JSON karena berstruktur dan hanya dibaca sebagai satu kesatuan (bukan untuk query relasional).

## 3.2.3 Spesifikasi Basis Data

Tipe data mengikuti rancangan fisik MySQL. Kolom `id_*` adalah `BIGINT AUTO_INCREMENT`.

### 1) Tabel `PENGGUNA`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_user | BIGINT | Tidak | Auto | PK | ID pengguna (admin). |
| 2 | username | VARCHAR(150) | Tidak | - | UNIQUE | Username login. |
| 3 | password | VARCHAR(128) | Tidak | - | - | Password ter-hash (PBKDF2 Django). |
| 4 | email | VARCHAR(254) | Ya | '' | - | Email admin. |
| 5 | first_name | VARCHAR(150) | Ya | '' | - | Nama depan. |
| 6 | last_name | VARCHAR(150) | Ya | '' | - | Nama belakang. |
| 7 | is_staff | BOOLEAN | Tidak | 0 | - | Hak akses admin Django. |
| 8 | is_superuser | BOOLEAN | Tidak | 0 | - | Superuser. |
| 9 | is_active | BOOLEAN | Tidak | 1 | - | Status akun. |
| 10 | date_joined | DATETIME | Tidak | now | - | Tanggal dibuat. |
| 11 | last_login | DATETIME | Ya | NULL | - | Login terakhir. |

### 2) Tabel `PENGATURAN_SEKOLAH`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_pengaturan | BIGINT | Tidak | Auto | PK | ID konfigurasi (singleton, selalu 1 baris). |
| 2 | nama_sekolah | VARCHAR(200) | Tidak | 'SMK Mahadhika 4 Jakarta' | - | Nama sekolah pada laporan. |
| 3 | alamat_sekolah | VARCHAR(255) | Ya | '' | - | Alamat sekolah. |
| 4 | jam_mulai_piket | TIME | Tidak | '07:00' | - | Awal jam piket untuk cek bentrok. |
| 5 | jam_selesai_piket | TIME | Tidak | '15:00' | - | Akhir jam piket. |
| 6 | jumlah_petugas_default | INT UNSIGNED | Tidak | 1 | >= 1 | Jumlah guru per slot. |
| 7 | jendela_pemerataan_minggu | INT UNSIGNED | Tidak | 4 | >= 1 | Jendela fairness (minggu). |
| 8 | izin_pengulangan_mingguan | BOOLEAN | Tidak | 0 | - | Fallback pengulangan dalam minggu. |
| 9 | hari_sekolah_default | JSON | Tidak | [0,1,2,3,4] | - | Hari default saat generate. |
| 10 | aturan_tie_breaker | VARCHAR(30) | Tidak | 'full_name' | - | `full_name`/`teacher_code`/`random_seeded`. |
| 11 | updated_at | DATETIME | Tidak | now | - | Waktu perubahan terakhir. |

### 3) Tabel `GURU`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_guru | BIGINT | Tidak | Auto | PK | ID guru. |
| 2 | kode_guru | VARCHAR(30) | Ya | NULL | UNIQUE | Kode guru (opsional). |
| 3 | nama_lengkap | VARCHAR(150) | Tidak | - | - | Nama lengkap; aplikasi mencegah duplikasi nama. |
| 4 | nip | VARCHAR(50) | Ya | '' | - | NIP/NUPTK. |
| 5 | mata_pelajaran | VARCHAR(100) | Ya | '' | - | Mata pelajaran utama. |
| 6 | no_telepon | VARCHAR(30) | Ya | '' | - | Nomor telepon. |
| 7 | status_aktif | BOOLEAN | Tidak | 1 | - | Hanya guru aktif menjadi kandidat. |
| 8 | created_at | DATETIME | Tidak | now | - | Tanggal dibuat. |
| 9 | updated_at | DATETIME | Tidak | now | - | Tanggal diubah. |

### 4) Tabel `JADWAL_MENGAJAR`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_jadwal | BIGINT | Tidak | Auto | PK | ID jadwal mengajar. |
| 2 | id_guru | BIGINT | Tidak | - | FK → GURU | Guru pemilik jadwal. |
| 3 | hari | INT | Ya | NULL | 0–6 | Hari mingguan. |
| 4 | tanggal_spesifik | DATE | Ya | NULL | - | Tanggal khusus (opsional). |
| 5 | jam_mulai | TIME | Tidak | - | - | Jam mulai mengajar. |
| 6 | jam_selesai | TIME | Tidak | - | > jam_mulai | Jam selesai mengajar. |
| 7 | mata_pelajaran | VARCHAR(120) | Ya | '' | - | Mata pelajaran. |
| 8 | kelas | VARCHAR(80) | Ya | '' | - | Kelas. |
| 9 | catatan | TEXT | Ya | '' | - | Catatan tambahan. |
| 10 | created_at | DATETIME | Tidak | now | - | Tanggal dibuat. |

**Aturan aplikasi:** `hari` atau `tanggal_spesifik` minimal salah satu terisi; `jam_selesai` harus lebih besar dari `jam_mulai`.

### 5) Tabel `KETERSEDIAAN_GURU`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_ketersediaan | BIGINT | Tidak | Auto | PK | ID ketersediaan. |
| 2 | id_guru | BIGINT | Tidak | - | FK → GURU | Guru terkait. |
| 3 | tanggal | DATE | Ya | NULL | - | Ketersediaan tanggal spesifik (prioritas utama). |
| 4 | hari | INT | Ya | NULL | 0–6 | Pola mingguan. |
| 5 | status_ketersediaan | VARCHAR(20) | Tidak | 'available' | `available`/`unavailable` | Status ketersediaan. |
| 6 | catatan | TEXT | Ya | '' | - | Alasan/catatan. |
| 7 | updated_at | DATETIME | Tidak | now | - | Waktu perubahan. |

**Aturan aplikasi:** `tanggal` atau `hari` minimal salah satu terisi. Jika tanggal spesifik ada, nilainya mengalahkan pola mingguan.

### 6) Tabel `DATASET_LATIH`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_dataset | BIGINT | Tidak | Auto | PK | ID baris dataset. |
| 2 | hari | VARCHAR(20) | Tidak | - | - | Nilai atribut hari. |
| 3 | status_ketersediaan | VARCHAR(30) | Tidak | - | - | `Tersedia`/`Tidak Tersedia`. |
| 4 | bentrok_mengajar | VARCHAR(30) | Tidak | - | - | `Bentrok`/`Tidak Bentrok`. |
| 5 | jumlah_piket_4minggu | INT | Tidak | - | >= 0 | Atribut numerik fairness. |
| 6 | status_aktif_guru | VARCHAR(20) | Tidak | - | - | `Aktif`/`Nonaktif`. |
| 7 | label_kelayakan | VARCHAR(20) | Tidak | - | `Layak`/`Tidak Layak` | Label target klasifikasi. |
| 8 | sumber_file | VARCHAR(255) | Ya | '' | - | Sumber data: nama file, `Seed Awal`, `Input Manual`, atau `Generate Jadwal #ID`. |
| 9 | imported_at | DATETIME | Tidak | now | - | Waktu masuk dataset. |

### 7) Tabel `RIWAYAT_TRAINING`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_training | BIGINT | Tidak | Auto | PK | ID hasil training. |
| 2 | versi | VARCHAR(50) | Tidak | - | - | Versi model (mis. `v1.0`). |
| 3 | tanggal_training | DATETIME | Tidak | now | - | Waktu training. |
| 4 | jumlah_dataset | INT UNSIGNED | Tidak | 0 | - | Total baris dataset. |
| 5 | jumlah_latih | INT UNSIGNED | Tidak | 0 | - | Jumlah data latih. |
| 6 | jumlah_uji | INT UNSIGNED | Tidak | 0 | - | Jumlah data uji. |
| 7 | metode_evaluasi | VARCHAR(80) | Tidak | - | - | Mis. `Holdout 80/20 Stratified (seed=42)`. |
| 8 | accuracy | DOUBLE | Tidak | 0 | 0–1 | Accuracy. |
| 9 | precision | DOUBLE | Tidak | 0 | 0–1 | Precision kelas Layak. |
| 10 | recall | DOUBLE | Tidak | 0 | 0–1 | Recall kelas Layak. |
| 11 | f1_score | DOUBLE | Tidak | 0 | 0–1 | F1-Score. |
| 12 | confusion_matrix | JSON | Ya | `{}` | - | TP, FP, FN, TN. |
| 13 | pohon_json | JSON | Ya | `{}` | - | Struktur pohon C4.5. |
| 14 | aturan_text | TEXT | Ya | '' | - | Aturan IF–THEN hasil ekstraksi. |
| 15 | gain_ratio_json | JSON | Ya | `{}` | - | Gain Ratio tiap fitur di root. |
| 16 | status_model | VARCHAR(20) | Tidak | 'valid' | `valid`/`invalid` | Status model. |
| 17 | catatan | TEXT | Ya | '' | - | Catatan validasi/peringatan. |

### 8) Tabel `PERIODE_PIKET`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_periode | BIGINT | Tidak | Auto | PK | ID periode. |
| 2 | nama | VARCHAR(120) | Ya | '' | - | Nama periode. |
| 3 | tanggal_mulai | DATE | Tidak | - | - | Awal periode. |
| 4 | tanggal_selesai | DATE | Tidak | - | >= tanggal_mulai | Akhir periode. |
| 5 | hari_sekolah_terpilih | JSON | Tidak | [] | - | Daftar tanggal ISO hari sekolah. |
| 6 | status | VARCHAR(20) | Tidak | 'draft' | `draft`/`final` | Status jadwal. |
| 7 | created_at | DATETIME | Tidak | now | - | Tanggal dibuat. |
| 8 | finalized_at | DATETIME | Ya | NULL | - | Waktu difinalisasi. |

### 9) Tabel `SLOT_PIKET`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_slot | BIGINT | Tidak | Auto | PK | ID slot. |
| 2 | id_periode | BIGINT | Tidak | - | FK → PERIODE_PIKET | Periode pemilik slot. |
| 3 | id_guru | BIGINT | Ya | NULL | FK → GURU | Guru bertugas (boleh kosong). |
| 4 | tanggal_piket | DATE | Tidak | - | - | Tanggal slot. |
| 5 | hari | INT | Tidak | - | 0–6 | Hari slot. |
| 6 | jumlah_dibutuhkan | INT UNSIGNED | Tidak | 1 | >= 1 | Kebutuhan petugas. |
| 7 | hasil_klasifikasi | VARCHAR(20) | Ya | '' | - | Hasil C4.5 untuk guru terpilih. |
| 8 | status_slot | VARCHAR(30) | Tidak | 'unfilled' | `filled`/`unfilled`/`warning_repeat` | Status pengisian. |
| 9 | alasan | TEXT | Ya | '' | - | Alasan kosong/peringatan. |
| 10 | snapshot_jumlah_piket | INT | Tidak | 0 | >= 0 | Jumlah piket 4 minggu saat generate. |
| 11 | override_manual | BOOLEAN | Tidak | 0 | - | Penanda diubah manual admin. |

### 10) Tabel `RIWAYAT_PIKET_FINAL`

| No | Nama Field | Tipe | Null | Default | Constraint | Keterangan |
|---|---|---|---|---|---|---|
| 1 | id_riwayat | BIGINT | Tidak | Auto | PK | ID histori. |
| 2 | id_periode | BIGINT | Ya | NULL | FK → PERIODE_PIKET | Periode asal. |
| 3 | id_guru | BIGINT | Ya | NULL | FK → GURU | Guru yang bertugas. |
| 4 | nama_guru_snapshot | VARCHAR(150) | Tidak | - | - | Nama guru saat difinalisasi. |
| 5 | tanggal_piket | DATE | Tidak | - | - | Tanggal piket. |
| 6 | hari | INT | Tidak | - | 0–6 | Hari piket. |
| 7 | sumber | VARCHAR(30) | Tidak | 'final_schedule' | `final_schedule`/`historical_import` | Sumber histori. |
| 8 | created_at | DATETIME | Tidak | now | - | Waktu dicatat. |

### Indeks yang Disarankan

| Tabel | Kolom Indeks | Alasan |
|---|---|---|
| GURU | `nama_lengkap`, `teacher_code` | Pencarian & sorting. |
| RIWAYAT_PIKET_FINAL | `(id_guru, tanggal_piket)` | Perhitungan fairness 4 minggu. |
| SLOT_PIKET | `(id_periode, tanggal_piket)` | Menampilkan slot per periode. |
| DATASET_LATIH | `label_kelayakan`, `sumber_file` | Filter kelas dan pelacakan sumber. |
| RIWAYAT_TRAINING | `(tanggal_training)` | Mengambil model valid terbaru. |

---

# 3.3 Perancangan Unified Modelling Language (UML)

## 3.3.1 Use Case Diagram

**Aktor:** Admin (satu-satunya aktor utama). Guru tidak memiliki akun pada MVP; jadwal final dibagikan oleh admin. Komponen C4.5 dan *scheduler* bersifat internal sistem, bukan aktor.

**Daftar Use Case:**

| Kode | Use Case | Aktor | Deskripsi Singkat |
|---|---|---|---|
| UC-01 | Login | Admin | Autentikasi ke sistem. |
| UC-02 | Logout | Admin | Keluar dari sistem. |
| UC-03 | Melihat Dashboard | Admin | Ringkasan guru, model, jadwal, fairness. |
| UC-04 | Kelola Data Guru | Admin | Tambah, lihat, ubah, aktif/nonaktif, cari. |
| UC-05 | Kelola Jadwal Mengajar | Admin | Tambah, ubah, hapus jadwal mengajar. |
| UC-06 | Kelola Ketersediaan Guru | Admin | Tambah, ubah, hapus ketersediaan. |
| UC-07 | Kelola Dataset Historis | Admin | Lihat, tambah, import, hapus baris dataset. |
| UC-08 | Melatih Model C4.5 | Admin | Validasi dataset, training, evaluasi, simpan model. |
| UC-09 | Generate Jadwal Piket | Admin | Membentuk draft jadwal otomatis. |
| UC-10 | Meninjau Draft Jadwal | Admin | Melihat preview slot dan ringkasan fairness. |
| UC-11 | Mengubah Slot Manual | Admin | Mengganti guru pada slot tertentu. |
| UC-12 | Generate Ulang | Admin | Membentuk ulang draft periode yang sama. |
| UC-13 | Menyimpan Jadwal Final | Admin | Finalisasi dan pencatatan histori. |
| UC-14 | Melihat Riwayat Jadwal | Admin | Daftar dan detail periode jadwal. |
| UC-15 | Export PDF | Admin | Unduh jadwal final sebagai PDF. |
| UC-16 | Export Excel | Admin | Unduh jadwal final sebagai XLSX. |
| UC-17 | Mengatur Pengaturan Sekolah | Admin | Parameter sekolah dan scheduler. |

**Relasi `<<include>>`:**
- UC-04 *include* **Cari Guru**.
- UC-07 *include* **Validasi Dataset**.
- UC-08 *include* **Validasi Dataset**.
- UC-09 *include* **Klasifikasi C4.5**, **Cek Ketersediaan**, **Cek Bentrok Mengajar**, **Hitung Fairness**, **Pilih Kandidat**.
- UC-11 *include* **Validasi Pilihan Manual**.
- UC-13 *include* **Catat Histori Piket Final**.
- UC-15 dan UC-16 *include* **Ambil Data Jadwal Final**.

### Diagram Use Case (PlantUML)

```plantuml
@startuml
left to right direction
skinparam packageStyle rectangle
actor "Admin" as Admin

rectangle "SISKEPI — Sistem Penjadwalan Piket Guru" {
  usecase "UC-01 Login" as UC01
  usecase "UC-02 Logout" as UC02
  usecase "UC-03 Melihat Dashboard" as UC03
  usecase "UC-04 Kelola Data Guru" as UC04
  usecase "Cari Guru" as UC04a
  usecase "UC-05 Kelola Jadwal Mengajar" as UC05
  usecase "UC-06 Kelola Ketersediaan Guru" as UC06
  usecase "UC-07 Kelola Dataset Historis" as UC07
  usecase "Validasi Dataset" as VAL
  usecase "UC-08 Melatih Model C4.5" as UC08
  usecase "UC-09 Generate Jadwal Piket" as UC09
  usecase "Klasifikasi C4.5" as C45
  usecase "Cek Ketersediaan" as AV
  usecase "Cek Bentrok Mengajar" as CF
  usecase "Hitung Fairness" as FA
  usecase "Pilih Kandidat" as SEL
  usecase "UC-10 Meninjau Draft Jadwal" as UC10
  usecase "UC-11 Mengubah Slot Manual" as UC11
  usecase "Validasi Pilihan Manual" as VMAN
  usecase "UC-12 Generate Ulang" as UC12
  usecase "UC-13 Menyimpan Jadwal Final" as UC13
  usecase "Catat Histori Piket Final" as HIST
  usecase "UC-14 Melihat Riwayat Jadwal" as UC14
  usecase "UC-15 Export PDF" as UC15
  usecase "UC-16 Export Excel" as UC16
  usecase "Ambil Data Jadwal Final" as FINAL
  usecase "UC-17 Mengatur Pengaturan" as UC17
}

Admin --> UC01
Admin --> UC02
Admin --> UC03
Admin --> UC04
Admin --> UC05
Admin --> UC06
Admin --> UC07
Admin --> UC08
Admin --> UC09
Admin --> UC10
Admin --> UC11
Admin --> UC12
Admin --> UC13
Admin --> UC14
Admin --> UC15
Admin --> UC16
Admin --> UC17

UC04 ..> UC04a : <<include>>
UC07 ..> VAL : <<include>>
UC08 ..> VAL : <<include>>
UC09 ..> C45 : <<include>>
UC09 ..> AV : <<include>>
UC09 ..> CF : <<include>>
UC09 ..> FA : <<include>>
UC09 ..> SEL : <<include>>
UC11 ..> VMAN : <<include>>
UC13 ..> HIST : <<include>>
UC15 ..> FINAL : <<include>>
UC16 ..> FINAL : <<include>>
@enduml
```

### Skenario Use Case Utama — UC-09 Generate Jadwal Piket

| Elemen | Deskripsi |
|---|---|
| **Aktor** | Admin |
| **Prakondisi** | Admin sudah login; data guru, ketersediaan, jadwal mengajar tersedia; model C4.5 berstatus valid. |
| **Pemicu** | Admin menekan tombol **Generate Draft Jadwal**. |
| **Alur Utama** | 1. Admin memilih rentang tanggal, hari sekolah, dan opsi fallback. 2. Sistem memvalidasi tanggal berada dalam periode. 3. Sistem membuat `DutyPeriod` berstatus draft. 4. Sistem mengambil model C4.5 valid terakhir. 5. Untuk setiap hari terpilih, sistem mengevaluasi seluruh guru aktif. 6. Sistem menampilkan preview draft dan ringkasan fairness. |
| **Alur Alternatif** | 3a. Tidak ada hari valid → pesan error, periode tidak dibuat. 4a. Model belum valid → pesan error, periode dihapus. |
| **Pascakondisi** | Draft jadwal tersimpan; slot bisa `filled`, `warning_repeat`, atau `unfilled`; hasil evaluasi kandidat dicatat ke dataset latih. |

## 3.3.2 Activity Diagram

Activity diagram menggambarkan alur aktivitas untuk proses-proses kunci. Diagram disajikan dengan Mermaid `flowchart` agar mudah digambar ulang.

### a) Activity Diagram Login

```mermaid
flowchart TD
    A["Admin membuka aplikasi"] --> B["Sistem menampilkan form login"]
    B --> C["Admin mengisi username & password"]
    C --> D["Sistem memvalidasi kredensial"]
    D --> E{"Valid?"}
    E -->|Tidak| F["Tampilkan pesan error login"] --> B
    E -->|Ya| G["Buat sesi login"]
    G --> H["Redirect ke Dashboard"]
    H --> I["Selesai"]
```

### b) Activity Diagram Training C4.5

```mermaid
flowchart TD
    A["Admin membuka menu Model C4.5"] --> B["Sistem memuat dataset & status validasi"]
    B --> C["Admin klik Jalankan Training"]
    C --> D["Sistem membaca seluruh TrainingDatasetRecord"]
    D --> E{"Dataset valid? minimal 10 baris, atribut lengkap, dua kelas"}
    E -->|Tidak| F["Tampilkan daftar error validasi"] --> Z["Selesai"]
    E -->|Ya| G["Stratified split 80% latih / 20% uji"]
    G --> H["Bangun pohon C4.5 pada data latih"]
    H --> I["Prediksi data uji & hitung metrik"]
    I --> J["Bangun pohon final dari seluruh data"]
    J --> K["Simpan ModelTrainingRun versi baru"]
    K --> L["Tampilkan accuracy, precision, recall, F1, confusion matrix, rules"]
    L --> Z
```

### c) Activity Diagram Generate Jadwal Piket

```mermaid
flowchart TD
    A["Admin membuka halaman Generate Jadwal"] --> B["Isi periode, pilih hari sekolah, opsi fallback"]
    B --> C{"Tanggal valid dalam periode?"}
    C -->|Tidak| D["Tampilkan pesan: pilih minimal satu hari valid"] --> B
    C -->|Ya| E{"Model C4.5 valid tersedia?"}
    E -->|Tidak| F["Tampilkan pesan: jalankan training"] --> B
    E -->|Ya| G["Buat DutyPeriod status draft"]
    G --> H["Ambil guru aktif, pengaturan sekolah, model valid"]
    H --> I["Untuk setiap hari sekolah terpilih"]
    I --> J["Evaluasi seluruh guru aktif"]
    J --> K["Cek ketersediaan & bentrok & fairness & klasifikasi C4.5"]
    K --> L{"Ada kandidat Layak yang belum bertugas di periode ini?"}
    L -->|Ya| M["Pilih kandidat fairness terkecil + tie-breaker"]
    L -->|Tidak| N{"Fallback pengulangan diizinkan & ada kandidat Layak?"}
    N -->|Ya| O["Pilih kandidat: tugas periode terkecil, lalu fairness, lalu tie-breaker"]
    N -->|Tidak| P["Buat slot unfilled + alasan"]
    M --> Q["Buat slot filled"]
    O --> R["Buat slot warning_repeat"]
    Q --> S["Catat evaluasi kandidat ke dataset latih"]
    P --> S
    R --> S
    S --> T{"Masih ada hari berikutnya?"}
    T -->|Ya| I
    T -->|Tidak| U["Redirect ke Preview Draft"]
    U --> V["Selesai"]
```

### d) Activity Diagram Preview, Edit, dan Finalisasi

```mermaid
flowchart TD
    A["Admin membuka Preview Draft"] --> B["Sistem menampilkan slot + ringkasan fairness"]
    B --> C{"Aksi admin?"}
    C -->|Ubah slot| D["Pilih guru pengganti / kosongkan"]
    D --> E["Validasi pilihan: aktif, tersedia, tidak bentrok, C4.5"]
    E --> F{"Ada masalah berat?"}
    F -->|Ya & tanpa override| G["Tolak perubahan + tampilkan alasan"] --> B
    F -->|Tidak / override| H["Simpan slot + status warning bila perlu"] --> B
    C -->|Generate ulang| I["Hapus slot draft lama, evaluasi ulang, ganti baris dataset periode"] --> B
    C -->|Simpan Final| J{"Periode sudah final? / duplikasi periode final?"}
    J -->|Ya| K["Tolak finalisasi"] --> B
    J -->|Tidak| L["Set status final + finalized_at"]
    L --> M["Catat setiap slot terisi ke FinalDutyRecord"]
    M --> N["Redirect ke Detail Jadwal Final"]
    N --> O["Selesai"]
```

### e) Activity Diagram Import Dataset

```mermaid
flowchart TD
    A["Admin memilih file CSV/XLSX"] --> B{"Ekstensi didukung?"}
    B -->|Tidak| C["Pesan: format harus .csv atau .xlsx"] --> Z["Selesai"]
    B -->|Ya| D["Baca baris & normalisasi nama kolom"]
    D --> E{"Kolom wajib lengkap?"}
    E -->|Tidak| F["Pesan: kolom wajib tidak ditemukan"] --> Z
    E -->|Ya| G["Validasi label & jumlah piket per baris"]
    G --> H["Bulk insert TrainingDatasetRecord"]
    H --> I["Tampilkan jumlah baris berhasil + error parsial"]
    I --> Z
```

## 3.3.3 Sequence Diagram

### a) Sequence Diagram Generate Jadwal

```mermaid
sequenceDiagram
    autonumber
    actor Admin
    participant View as SchedulingView
    participant Svc as SchedulingService
    participant C45 as C45Service
    participant ORM as Django ORM
    participant DB as Database

    Admin->>View: POST /jadwal-piket/
    View->>View: Validasi form & hari sekolah
    View->>ORM: create DutyPeriod(status=draft)
    ORM->>DB: INSERT periode_piket
    View->>Svc: generate_schedule_for_period(period, allow_repeat)
    Svc->>ORM: ModelTrainingRun.get_latest_valid()
    ORM->>DB: SELECT riwayat_training WHERE status=valid ORDER BY tanggal DESC
    DB-->>ORM: model_run
    ORM-->>Svc: model_run
    Svc->>ORM: Teacher.objects.filter(status_active=True)
    ORM->>DB: SELECT guru
    DB-->>ORM: daftar guru
    loop Setiap hari sekolah terpilih
        loop Setiap guru aktif
            Svc->>ORM: cek ketersediaan guru
            Svc->>ORM: cek bentrok jadwal mengajar
            Svc->>ORM: hitung piket 4 minggu (FinalDutyRecord)
            Svc->>C45: predict_one(tree_json, fitur)
            C45-->>Svc: label Layak/Tidak Layak
        end
        Svc->>Svc: pilih kandidat (fairness, tie-breaker, anti-repeat)
        Svc->>ORM: create DutySlot(filled/warning_repeat/unfilled)
        ORM->>DB: INSERT slot_piket
    end
    Svc->>ORM: ganti TrainingDatasetRecord periode ini
    ORM->>DB: DELETE + INSERT dataset_latih
    Svc-->>View: period (+ jumlah baris dataset)
    View-->>Admin: Redirect Preview Draft + pesan sukses
```

### b) Sequence Diagram Training C4.5

```mermaid
sequenceDiagram
    autonumber
    actor Admin
    participant View as DecisionTreeView
    participant Svc as C45TrainingService
    participant Alg as C45Algorithm
    participant ORM as Django ORM
    participant DB as Database

    Admin->>View: POST /model-c45/train/
    View->>Svc: train_and_evaluate_c45(test_ratio=0.2, seed=42)
    Svc->>ORM: ambil semua TrainingDatasetRecord
    ORM->>DB: SELECT dataset_latih
    DB-->>Svc: records
    Svc->>Svc: validate_training_dataset(records)
    alt Dataset tidak valid
        Svc-->>View: (None, validation)
        View-->>Admin: tampilkan error validasi
    else Dataset valid
        Svc->>Svc: stratified split 80/20
        Svc->>Alg: build_c45_tree(train_set, max_depth=6)
        Alg-->>Svc: eval_tree
        Svc->>Alg: predict_one(eval_tree, tiap data uji)
        Alg-->>Svc: label prediksi
        Svc->>Svc: compute_metrics(y_true, y_pred)
        Svc->>Alg: build_c45_tree(all_samples)
        Alg-->>Svc: full_tree
        Svc->>Alg: extract_rules(full_tree) & compute_root_gain_ratios
        Svc->>ORM: create ModelTrainingRun
        ORM->>DB: INSERT riwayat_training
        Svc-->>View: run + validation
        View-->>Admin: tampilkan metrik & rules
    end
```

### c) Sequence Diagram Finalisasi Jadwal

```mermaid
sequenceDiagram
    autonumber
    actor Admin
    participant View as SchedulingView
    participant Svc as SchedulingService
    participant ORM as Django ORM
    participant DB as Database

    Admin->>View: POST action=finalize
    View->>Svc: finalize_duty_period(period)
    Svc->>ORM: cek duplikasi periode final (rentang sama)
    ORM->>DB: SELECT periode_piket
    alt Duplikat ditemukan
        Svc-->>View: raise ValueError
        View-->>Admin: pesan error
    else Tidak duplikat
        Svc->>ORM: update status=final, finalized_at
        Svc->>ORM: hapus FinalDutyRecord lama periode ini
        loop Setiap slot dengan assigned_teacher
            Svc->>ORM: create FinalDutyRecord
        end
        ORM->>DB: INSERT riwayat_piket_final
        Svc-->>View: period
        View-->>Admin: Redirect Detail Final
    end
```

### d) Sequence Diagram Login

```mermaid
sequenceDiagram
    autonumber
    actor Admin
    participant View as AccountsView
    participant Auth as DjangoAuth
    participant ORM as Django ORM
    participant DB as Database

    Admin->>View: POST /login/
    View->>Auth: AuthenticationForm(request, data)
    Auth->>ORM: authenticate(username, password)
    ORM->>DB: SELECT pengguna WHERE username
    DB-->>ORM: user + hash password
    ORM-->>Auth: hasil verifikasi
    alt Kredensial valid
        Auth-->>View: user
        View->>Auth: login(request, user)
        View-->>Admin: Redirect Dashboard
    else Tidak valid
        View-->>Admin: form + pesan error
    end
```

## 3.3.4 Class Diagram

Class diagram memetakan kelas model (entitas) dan kelas *service* (logika bisnis). Kelas service memisahkan algoritma C4.5 dan aturan penjadwalan dari *view*.

### Diagram Class (Mermaid)

```mermaid
classDiagram
    direction LR

    class Teacher {
        +int id
        +string teacher_code
        +string full_name
        +string nip
        +string subject_area
        +string phone
        +bool status_active
        +datetime created_at
        +datetime updated_at
        +clean() void
    }

    class TeachingSchedule {
        +int id
        +int teacher_id
        +int weekday
        +date specific_date
        +time start_time
        +time end_time
        +string subject
        +string classroom
        +string notes
        +clean() void
    }

    class TeacherAvailability {
        +int id
        +int teacher_id
        +date date
        +int weekday
        +string available_status
        +string notes
        +clean() void
    }

    class TrainingDatasetRecord {
        +int id
        +string weekday_name
        +string availability_status
        +string teaching_conflict
        +int duty_count_4weeks
        +string teacher_active
        +string target_label
        +string source_file
        +datetime imported_at
    }

    class ModelTrainingRun {
        +int id
        +string version
        +datetime trained_at
        +int dataset_size
        +int train_size
        +int test_size
        +string evaluation_method
        +float accuracy
        +float precision
        +float recall
        +float f1_score
        +json confusion_matrix_json
        +json tree_json
        +string rules_text
        +json feature_importances_json
        +string model_status
        +string notes
        +get_latest_valid() ModelTrainingRun
    }

    class DutyPeriod {
        +int id
        +string name
        +date start_date
        +date end_date
        +json selected_school_days
        +string status
        +datetime created_at
        +datetime finalized_at
    }

    class DutySlot {
        +int id
        +int period_id
        +int assigned_teacher_id
        +date duty_date
        +int weekday
        +int required_count
        +string classification_result
        +string slot_status
        +string unfilled_reason
        +int fairness_count_snapshot
        +bool is_manual_override
    }

    class FinalDutyRecord {
        +int id
        +int period_id
        +int teacher_id
        +string teacher_name_snapshot
        +date duty_date
        +int weekday
        +string source
        +datetime created_at
    }

    class SchoolSettings {
        +int id
        +string school_name
        +time duty_start_time
        +time duty_end_time
        +int default_required_count
        +int fairness_window_weeks
        +bool allow_weekly_repeat_fallback
        +json default_school_days
        +string tie_breaker_rule
        +get_solo() SchoolSettings
    }

    class SchedulingService {
        +check_teacher_availability(teacher, date) tuple
        +check_teaching_conflict(teacher, date, start, end) tuple
        +get_fairness_count(teacher, date, weeks) int
        +evaluate_candidate(teacher, date, model_run, settings) CandidateEvaluation
        +generate_schedule_for_period(period, allow_repeat) DutyPeriod
        +validate_manual_slot_assignment(slot, teacher) tuple
        +finalize_duty_period(period) DutyPeriod
        +record_candidates_to_training_dataset(period, evals) int
    }

    class C45Service {
        +validate_training_dataset(records) DatasetValidationResult
        +train_and_evaluate_c45(test_ratio, seed) tuple
        +classify_candidate(model_run, features) string
        +build_c45_tree(samples, features, max_depth) dict
        +predict_one(tree, sample) string
        +extract_rules(tree) list
        +compute_root_gain_ratios(samples) dict
    }

    class DatasetService {
        +import_dataset_file(file, replace_existing) ImportResult
    }

    Teacher "1" --> "0..*" TeachingSchedule : memiliki
    Teacher "1" --> "0..*" TeacherAvailability : memiliki
    DutyPeriod "1" --> "0..*" DutySlot : berisi
    Teacher "0..1" --> "0..*" DutySlot : ditugaskan
    DutyPeriod "0..1" --> "0..*" FinalDutyRecord : menghasilkan
    Teacher "0..1" --> "0..*" FinalDutyRecord : tercatat

    SchedulingService ..> Teacher : menggunakan
    SchedulingService ..> TeacherAvailability : menggunakan
    SchedulingService ..> TeachingSchedule : menggunakan
    SchedulingService ..> FinalDutyRecord : menggunakan
    SchedulingService ..> ModelTrainingRun : menggunakan
    SchedulingService ..> TrainingDatasetRecord : menulis
    C45Service ..> TrainingDatasetRecord : membaca
    C45Service ..> ModelTrainingRun : menulis
    DatasetService ..> TrainingDatasetRecord : menulis
```

### Penjelasan Kelas Service

| Kelas | Tanggung Jawab |
|---|---|
| `SchedulingService` | Pemeriksaan ketersediaan, bentrok, fairness, evaluasi kandidat, generate, validasi edit manual, finalisasi, pencatatan dataset hasil generate. |
| `C45Service` | Validasi dataset, split, training, evaluasi, klasifikasi, ekstraksi aturan, gain ratio. |
| `DatasetService` | Import CSV/XLSX, normalisasi kolom, validasi label. |
| `ModelTrainingRun` | Menyimpan metadata model; `get_latest_valid()` mengambil model valid terbaru. |
| `SchoolSettings` | Singleton konfigurasi; `get_solo()` memastikan satu baris konfigurasi. |

---

# 3.4 Implementasi Metode

Sistem menggabungkan dua komponen metode:

1. **Decision Tree C4.5** — mengklasifikasikan setiap kandidat guru menjadi **Layak** atau **Tidak Layak**.
2. **Scheduler berbasis aturan** — memilih guru final berdasarkan kelayakan, ketersediaan, bentrok, fairness, dan pencegahan pengulangan.

C4.5 **tidak** melakukan optimasi penjadwalan; pemilihan akhir tetap dilakukan scheduler.

## 3.4.1 Definisi Atribut dan Label

| Kode | Atribut | Tipe | Nilai / Domain | Peran |
|---|---|---|---|---|
| C1 | Hari | Kategorikal | Senin, Selasa, Rabu, Kamis, Jumat, Sabtu | Input |
| C2 | Ketersediaan | Kategorikal | Tersedia, Tidak Tersedia | Input |
| C3 | Bentrok Mengajar | Kategorikal | Tidak Bentrok, Bentrok | Input |
| C4 | Jumlah Piket 4 Minggu | Numerik | Bilangan bulat >= 0 | Input |
| C5 | Status Aktif | Kategorikal | Aktif, Nonaktif | Input |
| Y | Label Kelayakan | Kategorikal | Layak, Tidak Layak | Target |

## 3.4.2 Validasi Dataset

Sebelum training, dataset diperiksa dengan aturan berikut:

1. Jumlah baris minimal **10**.
2. Semua atribut wajib terisi (tidak kosong).
3. `jumlah_piket_4minggu` berupa bilangan bulat **>= 0**.
4. Label hanya boleh **Layak** atau **Tidak Layak**.
5. Dataset harus memuat **kedua kelas**.
6. Baris identik dihitung sebagai **peringatan duplikasi** (bukan error).
7. Distribusi kelas di luar rentang 20%–80% menghasilkan **peringatan ketidakseimbangan**.

> Implementasi: `decision_tree/services.py → validate_training_dataset()`.

## 3.4.3 Pembagian Data (Stratified Holdout)

- Rasio data uji `test_ratio = 0.2` (80% latih, 20% uji).
- Pembagian dilakukan **per kelas** (*stratified*) agar kedua kelas terwakili.
- Seed acak `42` sehingga hasil **reproducible**.
- Jumlah data uji per kelas: `n_uji = max(1, round(n_kelas × 0.2))`, dengan pengaman agar data latih tidak kosong.

## 3.4.4 Perhitungan Entropy, Gain, dan Gain Ratio

**Entropy** himpunan S:

```
H(S) = - Σ [ p_i × log2(p_i) ]
```

dengan `p_i` = proporsi kelas ke-i pada S.

**Information Gain** atribut A:

```
Gain(S, A) = H(S) - Σ [ (|S_v| / |S|) × H(S_v) ]
```

**Split Information**:

```
SplitInfo(S, A) = - Σ [ (|S_v| / |S|) × log2(|S_v| / |S|) ]
```

**Gain Ratio** (kriteria pemilihan C4.5):

```
GainRatio(S, A) = Gain(S, A) / SplitInfo(S, A)
```

Atribut dengan **Gain Ratio terbesar** dipilih sebagai node pemisah. Jika `SplitInfo = 0`, atribut dilewati.

### Atribut Numerik (C4.5)

Untuk atribut numerik seperti `jumlah_piket_4minggu`:

1. Urutkan nilai unik.
2. Bentuk kandidat threshold di titik tengah dua nilai berurutan: `(v_i + v_{i+1}) / 2`.
3. Partisi menjadi `<= threshold` dan `> threshold`.
4. Hitung Gain Ratio setiap threshold; pilih yang terbesar.

### Contoh Ilustratif Perhitungan Manual (bukan data aktual)

Misalkan 6 data: 4 **Layak**, 2 **Tidak Layak**.

```
H(S) = -(4/6)·log2(4/6) - (2/6)·log2(2/6) = 0,918
```

Atribut **Ketersediaan** mempartisi sempurna:

- Tersedia: 4 data, semuanya Layak → H = 0
- Tidak Tersedia: 2 data, semuanya Tidak Layak → H = 0

```
Gain = 0,918 - [(4/6)·0 + (2/6)·0] = 0,918
SplitInfo = -(4/6)·log2(4/6) - (2/6)·log2(2/6) = 0,918
GainRatio = 0,918 / 0,918 = 1,000
```

Gain Ratio 1,000 menjadikan Ketersediaan kandidat split terbaik pada contoh ini.

## 3.4.5 Pembentukan Pohon Keputusan

Fungsi `build_c45_tree` bersifat rekursif dengan parameter:

- `max_depth = 6`
- `min_samples_split = 2`
- `features = [weekday_name, availability_status, teaching_conflict, duty_count_4weeks, teacher_active]`

**Kondisi berhenti (leaf):**

1. Semua label pada node sama → leaf label tersebut.
2. Tidak ada fitur tersisa.
3. Kedalaman mencapai `max_depth`.
4. Jumlah sampel < `min_samples_split`.
5. Tidak ada fitur dengan Gain Ratio > `1e-9`.

Leaf menyimpan label mayoritas, jumlah sampel, dan distribusi kelas.

**Catatan:** atribut numerik dapat digunakan kembali pada level yang lebih dalam (sesuai perilaku C4.5), sedangkan atribut kategorikal yang sudah dipakai dikeluarkan dari daftar fitur.

### Pseudocode Pembentukan Pohon

```
FUNCTION BuildTree(S, A, depth):
    IF semua label di S sama:
        RETURN Leaf(label, |S|)

    IF A kosong OR depth >= max_depth OR |S| < min_samples_split:
        RETURN Leaf(majority_label(S), |S|)

    baseEntropy <- Entropy(S)
    bestRatio <- 0
    bestFeature <- null
    bestPartitions <- {}

    FOR setiap fitur a IN A:
        IF a numerik:
            (ratio, threshold, partitions) <- BestNumericSplit(S, a, baseEntropy)
        ELSE:
            (ratio, partitions) <- BestCategoricalSplit(S, a, baseEntropy)
        IF ratio > bestRatio AND partitions tidak kosong:
            bestRatio <- ratio
            bestFeature <- a
            bestPartitions <- partitions

    IF bestFeature = null OR bestRatio <= 1e-9:
        RETURN Leaf(majority_label(S), |S|)

    IF bestFeature numerik:
        A' <- A                     // numerik boleh dipakai ulang
    ELSE:
        A' <- A tanpa bestFeature

    children <- {}
    FOR setiap (branch, subset) IN bestPartitions:
        children[branch] <- BuildTree(subset, A', depth + 1)

    RETURN Node(bestFeature, bestRatio, children)
```

## 3.4.6 Klasifikasi dan Ekstraksi Aturan

**Klasifikasi** (`predict_one`):

1. Mulai dari root.
2. Selama node bertipe `node`, ambil nilai fitur sampel.
3. Untuk split numerik: pilih cabang `<= threshold` atau `> threshold`.
4. Untuk split kategorikal: cari cabang yang nilainya sama.
5. Jika cabang tidak ditemukan, kembalikan `majority_label` node.
6. Jika mencapai leaf, kembalikan label leaf.

**Ekstraksi aturan** (`extract_rules`) menghasilkan aturan IF–THEN, contoh bentuk:

```
JIKA Ketersediaan = "Tersedia" DAN Bentrok Mengajar = "Tidak Bentrok"
    DAN Jumlah Piket 4 Minggu <= 3,5
MAKA Layak (n=...)
```

Aturan ditampilkan pada halaman Model C4.5 dan disimpan pada `rules_text`.

## 3.4.7 Evaluasi Model

Confusion matrix untuk kelas positif **Layak**:

|  | Prediksi Layak | Prediksi Tidak Layak |
|---|---|---|
| **Aktual Layak** | TP | FN |
| **Aktual Tidak Layak** | FP | TN |

Rumus metrik:

```
Accuracy  = (TP + TN) / (TP + TN + FP + FN)
Precision = TP / (TP + FP)
Recall    = TP / (TP + FN)
F1-Score  = 2 × (Precision × Recall) / (Precision + Recall)
```

Jika penyebut nol, nilai metrik didefinisikan 0. Hasil disimpan pada `ModelTrainingRun` beserta confusion matrix dan metode evaluasi.

## 3.4.8 Integrasi C4.5 dengan Scheduler

Untuk setiap kandidat guru pada tanggal slot, scheduler menjalankan urutan:

1. **Status aktif** — guru nonaktif langsung tidak layak.
2. **Ketersediaan** — cek tanggal spesifik terlebih dahulu; jika tidak ada, cek pola mingguan; jika tidak ada keduanya, default tersedia.
3. **Bentrok mengajar** — cek irisan jam jadwal mengajar dengan jam piket sekolah (`start < duty_end AND end > duty_start`).
4. **Fairness** — hitung jumlah `FinalDutyRecord` guru pada jendela `fairness_window_weeks` (default 4) sebelum tanggal slot.
5. **Klasifikasi C4.5** — susun fitur `{hari, ketersediaan, bentrok, jumlah piket, status aktif}`, lalu panggil `predict_one`.
6. **Kelayakan akhir** — `is_eligible = aktif AND tersedia AND tidak bentrok AND label C4.5 = Layak`.

**Pemilihan kandidat per hari:**

1. Ambil kandidat `is_eligible`.
2. Utamakan kandidat yang **belum bertugas** pada periode minggu yang sama.
3. Urutkan berdasarkan **fairness count** terkecil, lalu **tie-breaker**:
   - `full_name` (default) → alfabetis nama;
   - `teacher_code` → kode guru;
   - `random_seeded` → hash SHA-256 dari `tanggal:teacher_id` (deterministik).
4. Jika tidak ada kandidat baru tetapi `allow_repeat_fallback` aktif, pilih kandidat layak dengan jumlah tugas periode terkecil, lalu fairness, lalu tie-breaker; slot ditandai `warning_repeat`.
5. Jika tetap tidak ada, buat slot `unfilled` beserta alasan agregat (tidak tersedia, bentrok, Tidak Layak C4.5, sudah bertugas).

### Pseudocode Generate Jadwal

```
FUNCTION GenerateSchedule(period, allowRepeat):
    model <- ModelTrainingRun.get_latest_valid()
    IF model = null: RAISE "Model C4.5 belum valid"

    settings <- SchoolSettings.get_solo()
    teachers <- Teacher WHERE status_active = TRUE
    DELETE slots WHERE period = period
    assignedCount <- {}
    evaluationsByDate <- {}

    FOR setiap tanggal IN period.selected_school_days (urut):
        evaluations <- []
        FOR setiap guru IN teachers:
            ev <- EvaluateCandidate(guru, tanggal, model, settings)
            evaluations.tambah(ev)
        evaluationsByDate[tanggal] <- evaluations

        eligible <- evaluations WHERE is_eligible
        fresh <- eligible WHERE assignedCount[guru] = 0

        IF fresh tidak kosong:
            pilih fresh dengan (fairness terkecil, tie_breaker)
            buat slot filled
        ELSE IF eligible tidak kosong AND allowRepeat:
            pilih eligible dengan (assignedCount terkecil, fairness, tie_breaker)
            buat slot warning_repeat
        ELSE:
            buat slot unfilled dengan alasan agregat

        assignedCount[guru terpilih] += 1

    RecordCandidatesToDataset(period, evaluationsByDate)
    RETURN period
```

## 3.4.9 Pencatatan Hasil Generate ke Dataset Latih

Agar dataset historis terus bertambah, hasil evaluasi kandidat saat generate disimpan kembali ke `TrainingDatasetRecord`:

- **Cakupan:** seluruh guru kandidat × seluruh hari yang di-generate.
- **Atribut:** hari, ketersediaan, bentrok, jumlah piket 4 minggu, status aktif.
- **Label:** mengikuti **aturan dasar sekolah**:
  - `Layak` jika guru **aktif**, **tersedia**, dan **tidak bentrok**.
  - `Tidak Layak` jika salah satu tidak terpenuhi.
- **Anti-duplikasi:** baris lama milik periode yang sama ditandai dengan `source_file = "Generate Jadwal #<id> - <nama periode>"` dan **dihapus lalu ditulis ulang** saat generate ulang, sehingga tidak terjadi duplikasi.
- **Catatan metodologis:** label sengaja **tidak** memakai prediksi C4.5 agar dataset tidak “melingkar” ke model itu sendiri. Konsekuensinya, guru dengan beban piket tinggi namun tetap tersedia dapat berlabel `Layak`; jika ingin konsisten dengan data seed, aturan label dapat ditambah ambang beban piket.

> Implementasi: `scheduling/services.py → record_candidates_to_training_dataset()`.

---

# 3.5 Perancangan Antarmuka (User Interface)

## 3.5.1 Prinsip dan Design System

| Aspek | Ketentuan Implementasi |
|---|---|
| Framework UI | Django Templates (server-side rendering) + Tailwind CSS (CDN). |
| Bahasa | Indonesia. |
| Warna utama | Indigo (aksi utama), Slate (netral), Emerald (sukses), Amber (peringatan), Rose (error). |
| Layout | Sidebar kiri 256 px + header sticky + area konten maksimum 7xl. |
| Responsif | Sidebar berubah menjadi *drawer* pada layar < 1024 px; grid kartu menyesuaikan 1–4 kolom. |
| Komponen | `card`, `btn-primary`, `btn-secondary`, `btn-danger`, `form-input`, badge status, pagination, alert. |
| Navigasi aktif | Menu aktif ditandai latar indigo berdasarkan `request.resolver_match.view_name`. |
| Pesan sistem | Alert hijau/kuning/merah/biru di atas konten untuk sukses/peringatan/error/info. |

### Struktur Navigasi (Sitemap)

```
Dashboard
├── Data Master
│   ├── Data Guru
│   ├── Jadwal Mengajar
│   └── Ketersediaan Guru
├── Penjadwalan
│   ├── Generate Jadwal  →  Preview Draft  →  Detail Final
│   ├── Riwayat Jadwal
│   └── Laporan / Export
└── Sistem
    └── Pengaturan

Halaman pendukung (ditautkan dari halaman terkait):
├── Dataset Historis  (/dataset/)
└── Model C4.5        (/model-c45/)
```

> **Catatan implementasi:** pada `base.html` saat ini, menu **Dataset Historis** dan **Model C4.5** belum tampil permanen di sidebar; keduanya ditautkan dari halaman Dataset/Generate. Untuk sidang, disarankan menambahkannya ke sidebar di bawah “Penjadwalan” atau grup “Kecerdasan Sistem” agar sesuai rancangan.

## 3.5.2 Daftar Halaman

| No | Halaman | URL | Template | Komponen Utama |
|---|---|---|---|---|
| 1 | Login | `/login/` | `accounts/login.html` | Form username/password, pesan error. |
| 2 | Dashboard | `/` | `accounts/dashboard.html` | Kartu guru aktif, slot terbaru, tabel jadwal, ringkasan fairness. |
| 3 | Data Guru | `/guru/` | `teachers/list.html` | Pencarian, filter status, tabel, pagination, aksi aktif/nonaktif. |
| 4 | Form Guru | `/guru/tambah/`, `/guru/<id>/edit/` | `teachers/form.html` | Field identitas guru, validasi. |
| 5 | Detail Guru | `/guru/<id>/` | `teachers/detail.html` | Profil, jadwal mengajar, ketersediaan, histori piket. |
| 6 | Jadwal Mengajar | `/jadwal-mengajar/` | `teaching_schedules/list.html` | Tabel/filter, tombol tambah/edit/hapus. |
| 7 | Ketersediaan | `/ketersediaan/` | `availability/list.html` | Daftar status per tanggal/hari. |
| 8 | Dataset Historis | `/dataset/` | `historical_data/list.html` | Kartu ringkasan kelas, import file, tabel dataset. |
| 9 | Model C4.5 | `/model-c45/` | `decision_tree/index.html` | Tombol training, kartu metrik, confusion matrix, gain ratio, rules. |
| 10 | Generate Jadwal | `/jadwal-piket/` | `scheduling/generate.html` | Input periode, pemilih hari, opsi fallback, tombol generate. |
| 11 | Preview Draft | `/jadwal-piket/draft/<id>/` | `scheduling/preview.html` | Tabel slot, edit guru, ringkasan fairness, tombol generate ulang/finalisasi. |
| 12 | Riwayat Jadwal | `/jadwal-piket/riwayat/` | `scheduling/history.html` | Filter status/tanggal, tabel periode, pagination. |
| 13 | Detail Final | `/jadwal-piket/riwayat/<id>/` | `scheduling/detail.html` | Rincian slot final, tombol export. |
| 14 | Laporan/Export | `/laporan/` | `reports/index.html` | Daftar periode final, tombol unduh PDF/Excel. |
| 15 | Pengaturan | `/pengaturan/` | `accounts/settings.html` | Profil sekolah, jam piket, fairness, tie-breaker, hari default. |

## 3.5.3 Wireframe Halaman Kunci

### a) Login

```
┌──────────────────────────────────────────────────────┐
│                                                      │
│                 ┌────────────────────┐               │
│                 │      [SK] SISKEPI   │               │
│                 │  Piket Guru C4.5    │               │
│                 │                    │               │
│                 │  Username          │               │
│                 │  [______________]  │               │
│                 │  Password          │               │
│                 │  [______________]  │               │
│                 │  [   Masuk    ]    │               │
│                 │  (pesan error)     │               │
│                 └────────────────────┘               │
│                                                      │
└──────────────────────────────────────────────────────┘
```

### b) Dashboard

```
┌────────┬───────────────────────────────────────────────────────────┐
│SIDEBAR │ HEADER: Dashboard                        [+ Generate Jadwal]│
│        ├───────────────────────────────────────────────────────────┤
│Dashboard│ ┌──────────────────┐ ┌──────────────────┐               │
│Data    │ │ Guru Aktif       │ │ Slot Periode     │               │
│ Master │ │ 12 / 13 total    │ │ 4/5 (Draft)      │               │
│...     │ └──────────────────┘ └──────────────────┘               │
│        │ ┌──────────────────────────────┐ ┌──────────────────────┐ │
│        │ │ Jadwal Piket Terbaru         │ │ Ringkasan Beban Piket│ │
│        │ │ Tgl | Hari | Guru | Status   │ │ Nama         Nx      │ │
│        │ │ ...                          │ │ ...                  │ │
│        │ └──────────────────────────────┘ └──────────────────────┘ │
└────────┴───────────────────────────────────────────────────────────┘
```

### c) Data Guru

```
┌──────────────────────────────────────────────────────────────┐
│ [Cari nama/kode/mapel____] [Filter: Semua ▾]  [+ Tambah Guru]│
├──────────────────────────────────────────────────────────────┤
│ Kode | Nama Lengkap | Mapel | Telepon | Status | Aksi         │
│ G001 | Andi         | MTK   | 08xx    | Aktif  | Detail Edit  │
│ G002 | Budi         | RPL   | 08xx    | Aktif  | Detail Edit  │
│ ...                                                          │
├──────────────────────────────────────────────────────────────┤
│                                       « 1 2 3 »  (15/halaman)│
└──────────────────────────────────────────────────────────────┘
```

### d) Generate Jadwal

```
┌──────────────────────────────────────────────────────────────┐
│ Model C4.5 aktif: v1.x (Accuracy: xx%)   Jendela: 4 minggu   │
├──────────────────────────────────────────────────────────────┤
│ Nama Periode (opsional) [_______________________________]     │
│ Tanggal Mulai [2026-12-07]   Tanggal Selesai [2026-12-11]     │
│                                                              │
│ Pilih Hari Sekolah:                                          │
│  [x] Senin, 07 Des 2026   [x] Selasa, 08 Des 2026            │
│  [x] Rabu, 09 Des 2026    [x] Kamis, 10 Des 2026             │
│  [x] Jumat, 11 Des 2026                                      │
│                                                              │
│ [x] Izinkan pengulangan guru jika kandidat tidak mencukupi   │
│                                                              │
│                 [ Generate Draft Jadwal ]                    │
└──────────────────────────────────────────────────────────────┘
```

### e) Preview Draft

```
┌──────────────────────────────────────────────────────────────┐
│ Periode X [Draft]                    [Generate Ulang] [Final]│
│ 07/12/2026 – 11/12/2026 | Jam Piket 07:00–15:00 WIB          │
├──────────────────────────────────────────┬───────────────────┤
│ Daftar Slot Piket                        │ Ringkasan Fairness│
│ Hari/Tgl | Guru | C4.5/Status | Ubah     │ Nama   hist+wk=Σ  │
│ Senin 07 | Andi | Layak|Terisi| [▾][OK]  │ Andi   1 + 1 = 2  │
│ Selasa 08| Budi | Layak|Terisi| [▾][OK]  │ Budi   0 + 1 = 1  │
│ Rabu 09  | —    | -    |Kosong | [▾][OK]  │ ...               │
│ (alasan slot kosong ditampilkan)          │                   │
└──────────────────────────────────────────┴───────────────────┘
```

### f) Model C4.5

```
┌──────────────────────────────────────────────────────────────┐
│ Dataset: 60 baris (Layak: xx, Tidak Layak: yy)               │
│                              [ Jalankan Training C4.5 ]      │
├──────────┬──────────┬──────────┬──────────┐                  │
│ Accuracy │Precision │ Recall   │ F1-Score │                  │
│  xx%     │  xx%     │  xx%     │  xx%     │                  │
├──────────────────────────────┬───────────────────────────────┤
│ Confusion Matrix             │ Aturan IF–THEN (scroll)       │
│ Aktual\Pred | L | TL         │ JIKA ... MAKA Layak           │
│ Layak       |TP | FN         │ JIKA ... MAKA Tidak Layak     │
│ Tidak Layak |FP | TN         │ ...                           │
│ Gain Ratio Fitur (Root)      │                               │
└──────────────────────────────┴───────────────────────────────┘
```

### g) Dataset Historis

```
┌──────────────────────────────────────────────────────────────┐
│ Total | Layak | Tidak Layak | Status Validasi                │
├──────────────────────────────────────────────────────────────┤
│ [Pilih File .csv/.xlsx] [x] Ganti dataset lama [Import]      │
│                                [+ Tambah Manual] [Training →]│
├──────────────────────────────────────────────────────────────┤
│ Hari | Ketersediaan | Bentrok | Piket4 | Aktif | Label | Aksi│
│ Senin| Tersedia     | Tidak   | 2      | Aktif | Layak | Hapus│
│ ...                                                          │
└──────────────────────────────────────────────────────────────┘
```

### h) Pengaturan

```
┌──────────────────────────────────────────────────────────────┐
│ Nama Sekolah [________________________]                      │
│ Alamat       [________________________]                      │
│ Jam Piket    [07:00] s/d [15:00]                             │
│ Petugas/Hari [1]     Jendela Fairness [4] minggu             │
│ [x] Izinkan pengulangan mingguan                             │
│ Tie-breaker  [Alfabetis Nama Guru ▾]                         │
│ Hari Default [x]Sen [x]Sel [x]Rab [x]Kam [x]Jum [ ]Sab       │
│                                          [ Simpan ]          │
└──────────────────────────────────────────────────────────────┘
```

## 3.5.4 Perilaku Antarmuka dan Status

| Kondisi | Perilaku UI |
|---|---|
| Model C4.5 belum valid | Halaman Generate menampilkan banner peringatan dan tombol Generate dinonaktifkan. |
| Dataset tidak valid | Tombol training dinonaktifkan; daftar error validasi ditampilkan. |
| Slot kosong | Baris ditandai badge merah “Kosong” beserta alasan (tidak tersedia/bentrok/Tidak Layak/sudah bertugas). |
| Pengulangan guru | Badge kuning “Terisi (Pengulangan Mingguan)” + catatan. |
| Edit manual bermasalah | Perubahan ditolak dan alasan ditampilkan; admin dapat memaksa dengan opsi override. |
| Finalisasi | Dialog konfirmasi; jadwal final dikunci dari edit/regenerate. |
| Generate sukses | Pesan sukses menyebutkan jumlah baris dataset historis yang ditambahkan/diperbarui. |
| Export | Tombol unduh PDF/Excel hanya tersedia untuk periode final. |
| Empty state | Tabel menampilkan pesan kosong yang informatif (mis. “Belum ada jadwal”). |

## 3.5.5 Responsivitas

- **Desktop (≥1024 px):** sidebar tetap, grid 2–4 kolom, tabel penuh.
- **Tablet (640–1023 px):** sidebar *drawer*, kartu 2 kolom, tabel dapat digulir horizontal.
- **Mobile (<640 px):** sidebar *drawer*, kartu 1 kolom, tombol aksi menumpuk vertikal, tabel digulir horizontal.

---

## Lampiran — Checklist Data yang Perlu Diisi Saat Menyusun Bab III

- [ ] Screenshot asli setiap halaman untuk subbab 3.5.
- [ ] Hasil training aktual (accuracy, precision, recall, F1, confusion matrix, gain ratio) untuk 3.4.7.
- [ ] Contoh pohon/rules aktual dari sistem untuk 3.4.6.
- [ ] ERD final yang digambar ulang di draw.io/StarUML (sesuai format kampus).
- [ ] Use case, activity, sequence, class diagram final yang digambar ulang.
- [ ] Konfirmasi DBMS yang dipakai saat sidang (SQLite pengembangan vs MySQL produksi).
- [ ] Konfirmasi apakah menu Dataset Historis & Model C4.5 akan ditambahkan ke sidebar.
