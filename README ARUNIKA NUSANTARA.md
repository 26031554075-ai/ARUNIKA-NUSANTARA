# Arunika Nusantara

Game kuis sejarah Indonesia berbasis Python + Pygame. pemain  akan  menjawab 5 soal di tiap era, dan kalau lolos era berikutnya kebuka. Salah jawab nyawa berkurang, nyawa habis ya ulang era dari awal.


## Isi game

Ada 7 era yang harus dilewati berurutan:

1. Zaman Prasejarah
2. Kerajaan Hindu-Buddha
3. Majapahit & Kerajaan Islam
4. Masa Kolonial
5. Pergerakan Nasional
6. Proklamasi Kemerdekaan
7. Indonesia Modern

Tiap era dibuka dengan ringkasan materi singkat (3 poin), lalu lanjut ke 5 soal pilihan ganda. Soal dan urutan pilihannya diacak tiap main, jadi nggak bisa hafal posisi jawaban.

Ada 3 tingkat kesulitan: **Mudah**, **Sedang**, **Susah**. Progresnya dipisah per tingkat, jadi tamat di Mudah belum tentu kebuka di Susah.

## Aturan main

- 3 nyawa per era. Jawaban salah atau waktu habis = nyawa berkurang 1.
- Waktu tiap soal 20 detik.
- Jawaban benar dapat 100 poin + (sisa detik x 5). Makin cepat jawab, makin gede poinnya.
- Bintang di tiap era = jumlah nyawa yang tersisa pas era selesai (maksimal 3).
- Nyawa habis sebelum soal ke-5 selesai, era harus diulang dan era berikutnya tetap terkunci.
- Tamatin ketujuh era buat dapat gelar akhir:
  - 19 bintang ke atas: Sejarawan Legendaris
  - 14 bintang ke atas: Profesor Sejarah
  - di bawah itu: Penjelajah Waktu

Skor dan bintang tersimpan otomatis per nickname, jadi bisa ditutup dulu terus lanjut lain kali. Satu laptop bisa dipakai beberapa pemain gantian.

## Cara menjalankan

Butuh Python 3 dan Pygame.

```
pip install pygame
python coding_project_pemrograman_dasar_fiks.py
```

Game langsung jalan fullscreen. Waktu pertama dibuka agak lama di layar "Menyiapkan suara...", soalnya semua musik dan efek suaranya dibuat langsung lewat kode (nggak ada file mp3/wav). Sabar sebentar, cuma sekali di awal.

## File yang dibutuhkan

Susunan foldernya kira-kira begini:

```
.
├── coding_project_pemrograman_dasar_fiks.py
├── soal.json          (wajib)
├── progres.json       (dibuat otomatis)
├── gambar/            (wajib)
│   ├── awal.jpg
│   └── era1.jpg ... era7.jpg

```

**soal.json** wajib ada di folder yang sama dengan file .py. Kalau nggak ada atau formatnya salah, game langsung berhenti dan kasih tahu bagian mana yang bermasalah. Strukturnya:

```json
{
  "mudah":  [ [soal, soal, soal, soal, soal], ...7 era... ],
  "sedang": [ ... ],
  "susah":  [ ... ]
}
```

Tiap tingkat harus berisi 7 era, tiap era harus 5 soal, dan tiap soal formatnya:

```json
{
  "pertanyaan": "Kapan Sumpah Pemuda diikrarkan?",
  "pilihan": ["1928", "1908", "1945", "1955"],
  "penjelasan": "Sumpah Pemuda diikrarkan pada 28 Oktober 1928."
}
```

Perhatian: **pilihan pertama selalu jawaban yang benar**. Nanti game yang ngacak posisinya sendiri.

**gambar/** isinya background tiap era (`era1` sampai `era7`) plus `awal` untuk layar judul. Format .jpg, .jpeg, atau .png. Kalau gambarnya nggak ada, game pakai ilustrasi sederhana buatan kode, jadi tetap bisa jalan.

**font/** juga opsional. Kalau nggak ada, game pakai font bawaan komputer.

## Kontrol

Bisa pakai mouse, bisa juga keyboard.

| Tombol | Fungsi |
| --- | --- |
| Klik / Spasi / Enter | Lanjut, pilih tombol |
| 1 - 4 | Jawab soal |
| 1 - 3 | Pilih tingkat kesulitan |
| 1 - 7 | Pilih era di peta |
| G | Ganti pemain (di beranda) |
| R / P | Main lagi / ke peta (di layar hasil) |
| M | Musik on/off |
| N | Efek suara on/off |
| Esc | Kembali / keluar |



