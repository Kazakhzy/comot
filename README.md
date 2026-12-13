# Sosmed Downloader

Unduh video atau foto dari post Instagram, TikTok, Facebook, dan X dalam satu app.

## Cara pakai

1. Klik dua kali `Jalankan.bat`. Jendela app akan terbuka.
2. Salin link post, tempel di kotak, lalu tekan **Download** (atau Enter).
3. Hasilnya tersimpan di `Downloads\Sosmed Downloader`, dipisah per platform. Folder bisa diganti di **Pengaturan**.

Pilihan jenis unduhan:

- **Otomatis** - ambil video kalau ada, kalau tidak ada ambil fotonya.
- **Video** - video kualitas terbaik (MP4).
- **Foto** - semua gambar di post.
- **Audio MP3** - suaranya saja.

## Fitur tampilan

- **Galeri**: semua hasil unduhan tampil sebagai kisi, bisa disaring per platform, dan tetap ada saat app dibuka lagi.
- **Pratinjau**: klik hasil unduhan untuk memutar video atau melihat foto langsung di app.
- **Tempel di mana saja**: `Ctrl+V` di jendela app, atau seret link ke jendela untuk langsung mengunduh.
- **Batal dan coba lagi**: unduhan yang sedang jalan bisa dibatalkan, yang gagal bisa diulang.
- **Tema** terang, gelap, atau ikut sistem.

## Post privat atau yang wajib login

Buka **Pengaturan** lalu pilih browser tempat kamu sudah login. Foto Instagram hampir selalu butuh ini.
Alternatifnya, taruh file `cookies.txt` (format Netscape) di folder ini dan pilih "Pakai file cookies.txt".

## Kalau unduhan mulai sering gagal

Situs sosmed sering berubah. Jalankan `Update.bat`, lalu tutup app dengan tombol **Keluar** dan buka lagi.

## Yang dibutuhkan

- Python 3.10 ke atas
- ffmpeg (untuk menggabung video + audio dan membuat MP3)

Pakai hanya untuk konten milikmu sendiri atau yang memang boleh kamu simpan.
