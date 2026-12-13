<p align="center"><img src="assets/icon.png" width="112" alt="Ikon Comot"></p>

# Comot

*Comot* (kata kerja, bahasa sehari-hari): ngambil sesuatu dengan cepat. Persis itu yang dikerjain app ini.

Satu app buat nyomot video dan foto dari **Instagram, TikTok, Facebook, dan X**. Tempel link, klik download, beres. Tanpa iklan, tanpa kualitas yang dipotong, dan jalannya di komputermu sendiri.

## Awalnya gara-gara apa?

Pernah mau nyimpen satu video doang, terus ujung-ujungnya malah capek sendiri? Aku sering.

Tiap cari "download video TikTok" atau "save reels IG", yang ketemu selalu situs yang polanya mirip-mirip:

- **Iklannya kebanyakan.** Baru klik tombol download, yang kebuka malah tab baru, pop-up, atau tombol "Download" palsu yang isinya iklan.
- **Kualitasnya dibatasi.** Videonya turun burem, atau versi HD-nya dikunci di balik "premium".
- **Satu situs cuma buat satu sosmed.** Situs A buat TikTok, situs B buat Instagram, situs C buat X. Bookmark jadi penuh, dan tiap situs punya ulahnya sendiri.

Padahal maunya simpel: tempel link, dapat filenya, selesai.

## Jadi solusinya apa?

Ya bikin sendiri. Comot itu app kecil yang jalan di komputermu, bukan di situs orang:

- **Satu tempat buat empat platform.** Instagram, TikTok, Facebook, dan X masuk semua. App-nya otomatis ngenalin link-nya dari mana.
- **Nol iklan.** Nggak ada pop-up, nggak ada tombol jebakan, nggak ada yang dilacak.
- **Kualitas terbaik yang tersedia.** Yang diambil selalu versi paling bagus dari post-nya, bukan versi hemat.
- **Semuanya lokal.** Link yang kamu tempel nggak mampir ke server siapa pun selain sosmed-nya sendiri.

## Bisa apa aja?

- **Empat jenis unduhan**: Otomatis (video kalau ada, kalau nggak ya fotonya), Video, Foto, atau Audio MP3.
- **Banyak link sekaligus.** Tempel beberapa link, satu per baris, dan semuanya antre sendiri.
- **Galeri.** Hasil unduhan tampil sebagai kisi thumbnail, bisa disaring per platform, dan tetap ada pas app dibuka lagi.
- **Pratinjau di dalam app.** Klik thumbnail buat langsung muter video atau lihat foto, geser pakai tombol panah.
- **Tempel di mana aja.** `Ctrl+V` di jendela app langsung masuk ke kotak link. Link juga bisa diseret ke jendela buat langsung diunduh.
- **Batal dan coba lagi.** Unduhan yang lagi jalan bisa dibatalin, yang gagal bisa diulang sekali klik.
- **Dua bahasa.** Indonesia atau English, tinggal pencet tombol `ID / EN`.
- **Tema terang dan gelap**, plus warna latar yang ikut berubah sesuai platform link-nya.

## Cara pakai

Yang perlu ada di komputer (Windows):

- [Python](https://www.python.org/downloads/) 3.10 ke atas
- [ffmpeg](https://ffmpeg.org/), buat nyatuin video + audio dan bikin MP3. Paling gampang lewat `winget install Gyan.FFmpeg`

Terus:

1. Unduh atau clone repo ini.
2. Klik dua kali `Jalankan.bat`. Pertama kali dia nyiapin dulu sebentar, habis itu jendela app kebuka.
3. Salin link post dari sosmed, tempel di kotak, tekan **Download** atau Enter.

Biar makin berasa app beneran, klik dua kali `Buat Shortcut.bat`. Nanti muncul shortcut **Comot** lengkap dengan ikonnya di Desktop.

Filenya masuk ke `Downloads\Comot`, dipisah per platform. Mau pindah folder? Ganti aja di **Pengaturan**.

## Kalau post-nya privat atau minta login

Beberapa post cuma bisa dibuka kalau kamu login, dan foto Instagram hampir selalu begitu. Caranya:

1. Login dulu ke akunmu di browser seperti biasa.
2. Di app, buka **Pengaturan** dan pilih browser itu di bagian login.

Firefox biasanya paling lancar. Chrome dan Edge kadang nolak dibaca kalau lagi kebuka. Pilihan lainnya: taruh file `cookies.txt` (format Netscape) di folder app, lalu pilih "Pakai file cookies.txt".

Cookie-nya cuma dibaca di komputermu dan cuma dikirim ke sosmed yang bersangkutan.

## Kalau tiba-tiba sering gagal

Santai, biasanya bukan app-nya yang rusak. Sosmed itu rajin ganti-ganti dalemannya, jadi mesin pengunduhnya perlu ikut diperbarui:

1. Jalankan `Update.bat`.
2. Tutup app pakai tombol **Keluar**, lalu buka lagi.

## Di balik layar

App ini sebenarnya cuma "muka" yang enak dipakai buat tiga alat sumber terbuka yang udah teruji:

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) buat video dan audio
- [gallery-dl](https://github.com/mikf/gallery-dl) buat foto
- [ffmpeg](https://ffmpeg.org/) buat nyatuin dan ngonversi file

Pas dijalankan, app bikin server kecil di `127.0.0.1` yang cuma bisa diakses dari komputermu sendiri, lalu nampilin tampilannya di jendela browser. Nggak ada akun, nggak ada server pusat.

## Yang perlu kamu tahu

- Sementara ini baru buat **Windows**.
- Yang didukung itu link **post** (video, reels, foto, tweet), bukan link profil atau beranda.
- Kecepatan dan kualitas tetap tergantung apa yang disediain sosmed-nya.
- Riwayat perubahan ada di [CHANGELOG.md](CHANGELOG.md).

## Catatan

Pakai app ini buat konten milikmu sendiri atau yang memang boleh kamu simpan, dan hormati hak pembuat kontennya.

App ini proyek mandiri, nggak berafiliasi dengan Instagram, TikTok, Facebook, maupun X. Nama dan logo tiap platform adalah merek dagang pemiliknya masing-masing, dan di sini cuma dipakai sebagai penanda link-nya dari mana. Bentuk ikonnya diambil dari [Simple Icons](https://simpleicons.org/).

Kodenya berlisensi [MIT](LICENSE). Singkatnya: bebas kamu pakai, ubah, dan bagiin lagi, asal catatan lisensinya tetap ikut.
