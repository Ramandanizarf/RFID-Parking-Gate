# RFID E-Money Parking System

Sistem ini merupakan prototipe **E-Money berbasis RFID** yang dibuat
untuk mempelajari alur kerja uang elektronik: kartu dikenali melalui
UID, saldo disimpan di database, saldo dapat diisi ulang, dan saldo
digunakan untuk melakukan pembayaran.

Simulasi parkir digunakan sebagai contoh transaksi pembayaran. Fokus
utama proyek ini adalah memahami hubungan antara kartu RFID,
mikrokontroler ESP8266, aplikasi web, server, dan database.

## 1. Tujuan Sistem

-   Membaca UID kartu RFID menggunakan modul MFRC522.
-   Menghubungkan ESP8266 ke jaringan Wi-Fi.
-   Mengirim UID kartu ke server melalui HTTP.
-   Memeriksa data kartu dan statusnya.
-   Menampilkan serta mengelola data kartu melalui dashboard admin.
-   Melakukan top-up saldo.
-   Memproses pembayaran simulasi menggunakan saldo kartu.
-   Menyimpan riwayat transaksi dan aktivitas pembacaan RFID.

## 2. Teknologi yang Digunakan

  Komponen                        Teknologi
  ------------------------------- ----------------------------------
  Mikrokontroler                  ESP8266 NodeMCU ESP-12E
  Pembaca kartu                   RFID-RC522 (MFRC522)
  Bahasa program mikrokontroler   C++ (Arduino IDE)
  Backend                         Python Flask
  Database                        SQLite
  Antarmuka web                   HTML, CSS, Bootstrap, JavaScript
  Komunikasi perangkat-server     HTTP dengan payload JSON

## 3. Arsitektur Sistem

``` text
Kartu RFID
    |
    v
Modul MFRC522
    |
    v
ESP8266 NodeMCU
    |
    | Wi-Fi / HTTP POST (JSON berisi UID)
    v
Flask Server (Python)
    |
    v
Database SQLite
    |
    v
Dashboard Admin
```

ESP8266 membaca UID kartu dan mengirimkannya ke server. Flask memproses
permintaan, memeriksa data kartu, menjalankan logika transaksi, lalu
menyimpan perubahan ke SQLite. Dashboard web digunakan admin untuk
mengelola kartu, melakukan top-up, dan melihat data transaksi.

## 4. Komponen Perangkat Keras dan Koneksi

Komponen utama: - ESP8266 NodeMCU ESP-12E - Modul RFID-RC522 - Kartu
atau tag RFID yang kompatibel - Kabel jumper - Komputer/laptop sebagai
server

### Wiring MFRC522 ke NodeMCU

  Pin MFRC522   Pin NodeMCU
  ------------- -------------
  SDA / SS      D8 (GPIO15)
  SCK           D5 (GPIO14)
  MOSI          D7 (GPIO13)
  MISO          D6 (GPIO12)
  RST           D2 (GPIO4)
  GND           GND
  3.3V          3V3

**Penting:** Modul MFRC522 menggunakan tegangan 3,3 V. Jangan
menghubungkan pin VCC modul ke 5 V.

## 5. Struktur Proyek

``` text
RFID/
├── server.py
├── RFID.ino
├── emoney.db
└── templates/
    ├── login.html
    └── dashboard.html
```

Keterangan: - `RFID.ino`: program ESP8266 untuk membaca UID dan
mengirimkannya ke server. - `server.py`: aplikasi Flask, route, logika
transaksi, dan inisialisasi database. - `emoney.db`: database SQLite
yang dibuat/digunakan oleh aplikasi. - `templates/login.html`: halaman
login admin. - `templates/dashboard.html`: dashboard pengelolaan sistem.

File database dapat dibuat otomatis saat fungsi inisialisasi database
dijalankan. Jangan menghapus `emoney.db` jika ingin mempertahankan data
yang sudah tersimpan.

## 6. Konfigurasi Jaringan dan IP Address

Bagian ini penting karena **SSID, password Wi-Fi, dan alamat IP server
dapat berbeda pada setiap jaringan**. Konfigurasi yang digunakan pada
satu jaringan belum tentu dapat dipakai pada jaringan lain.

### A. Persyaratan jaringan

Sebelum menjalankan sistem, pastikan: 1. Laptop yang menjalankan Flask
dan ESP8266 terhubung ke jaringan Wi-Fi yang sama, atau berada pada
jaringan yang mengizinkan komunikasi antarperangkat. 2. ESP8266 dapat
menjangkau alamat IP laptop. 3. Laptop mengizinkan koneksi masuk ke port
TCP `5000` melalui Windows Firewall. 4. Jaringan tidak mengaktifkan
fitur AP/client isolation yang memblokir komunikasi antarperangkat.

ESP8266 harus menggunakan Wi-Fi 2,4 GHz. ESP8266 tidak mendukung koneksi
Wi-Fi 5 GHz.

### B. Mengetahui alamat IP laptop

Alamat IP laptop adalah alamat yang harus dituju ESP8266 untuk mengirim
data ke Flask.

Pada Windows: 1. Hubungkan laptop ke jaringan Wi-Fi yang akan digunakan.
2. Buka Command Prompt (CMD). 3. Jalankan:

``` bash
ipconfig
```

4.  Cari bagian adapter Wi-Fi yang sedang digunakan.
5.  Catat nilai **IPv4 Address**. Contohnya `192.168.1.46`.

Gunakan alamat IPv4 dari adapter yang terhubung ke jaringan yang sama
dengan ESP8266. Jangan menggunakan `127.0.0.1` sebagai alamat server
pada ESP8266 karena alamat tersebut menunjuk ke perangkat ESP8266 itu
sendiri, bukan laptop.

### C. Mengatur alamat IP server pada ESP8266

Buka file `RFID.ino`, lalu cari baris:

``` cpp
const char* serverUrl = "http://192.168.1.46:5000/rfid";
```

Ganti `192.168.1.46` dengan alamat IPv4 laptop yang diperoleh dari
`ipconfig`.

Contoh: jika IP laptop pada jaringan baru adalah `192.168.0.15`, ubah
menjadi:

``` cpp
const char* serverUrl = "http://192.168.0.15:5000/rfid";
```

Jangan mengubah port `5000` dan path `/rfid` selama konfigurasi Flask
masih menggunakan port dan endpoint tersebut.

### D. Mengatur SSID dan password Wi-Fi

Pada file `RFID.ino`, cari:

``` cpp
const char* ssid = "NAMA_WIFI";
const char* password = "PASSWORD_WIFI";
```

Ganti dengan nama dan password jaringan Wi-Fi yang digunakan. Contoh:

``` cpp
const char* ssid = "WiFi_Laboratorium";
const char* password = "password_wifi";
```

SSID dan password harus sesuai, termasuk huruf besar/kecil dan karakter
khusus. Setelah mengubah konfigurasi jaringan, upload ulang program ke
ESP8266 melalui Arduino IDE.

### E. Menjalankan Flask agar dapat diakses ESP8266

Pada bagian akhir `server.py`, Flask perlu dijalankan dengan host
`0.0.0.0` dan port `5000`, misalnya:

``` python
app.run(
    host="0.0.0.0",
    port=5000,
    debug=False
)
```

`0.0.0.0` membuat Flask menerima koneksi melalui antarmuka jaringan
laptop, bukan hanya koneksi lokal. ESP8266 tetap mengaksesnya
menggunakan alamat IPv4 laptop, bukan alamat `0.0.0.0`.

Jalankan server dari terminal:

``` bash
python server.py
```

Jika Windows Firewall menampilkan permintaan izin akses jaringan untuk
Python, izinkan akses pada jaringan yang sedang digunakan. Jika koneksi
tetap gagal, periksa aturan inbound Windows Defender Firewall untuk TCP
port `5000`.

### F. Contoh konfigurasi pada jaringan berbeda

Misalnya konfigurasi jaringan pertama:

  Pengaturan           Jaringan A
  -------------------- ---------------------------------
  SSID                 `WiFi_Rumah`
  IP laptop            `192.168.1.46`
  URL server ESP8266   `http://192.168.1.46:5000/rfid`

Ketika sistem dipindahkan ke jaringan lain:

  Pengaturan           Jaringan B
  -------------------- ---------------------------------
  SSID                 `WiFi_Laboratorium`
  IP laptop            `192.168.0.15`
  URL server ESP8266   `http://192.168.0.15:5000/rfid`

Nilai di atas hanya contoh. Gunakan SSID, password, dan IP yang
benar-benar diperoleh dari jaringan tempat sistem dijalankan.

### G. Checklist jika ESP8266 gagal terhubung ke server

Jika Serial Monitor menampilkan `Gagal menghubungi server`, periksa
secara berurutan:

1.  Pastikan ESP8266 berhasil terhubung ke Wi-Fi.
2.  Pastikan laptop dan ESP8266 berada pada jaringan yang sama atau
    dapat saling berkomunikasi.
3.  Jalankan `ipconfig` kembali dan pastikan IP laptop belum berubah.
4.  Pastikan `serverUrl` pada `RFID.ino` menggunakan IP laptop yang
    benar.
5.  Pastikan Flask sedang berjalan pada port `5000`.
6.  Pastikan `server.py` menggunakan `host="0.0.0.0"`.
7.  Periksa izin Windows Firewall untuk koneksi TCP port `5000`.
8.  Pastikan fitur AP/client isolation pada router tidak memblokir
    komunikasi perangkat.

Jika laptop berpindah jaringan atau alamat IPv4 berubah, perbarui
`serverUrl` pada `RFID.ino` dan upload ulang program ke ESP8266.

## 7. Persiapan dan Instalasi

### A. Persiapan ESP8266

1.  Buka Arduino IDE.
2.  Pastikan board ESP8266 sudah terpasang pada Board Manager.
3.  Pilih board **NodeMCU 1.0 (ESP-12E Module)**.
4.  Pasang library:
    -   `ESP8266WiFi`
    -   `ESP8266HTTPClient`
    -   `MFRC522`
5.  Sesuaikan SSID, password Wi-Fi, dan IP server pada `RFID.ino`
    mengikuti bagian Konfigurasi Jaringan dan IP Address.
6.  Hubungkan NodeMCU dan MFRC522 sesuai tabel wiring.
7.  Upload program ke NodeMCU.

### B. Persiapan Flask

Pastikan Python sudah terpasang. Buka terminal pada folder proyek,
kemudian instal Flask:

``` bash
pip install Flask
```

Jika menggunakan virtual environment, aktifkan environment tersebut
sebelum menjalankan perintah instalasi dan server.

Jalankan aplikasi:

``` bash
python server.py
```

Server berjalan pada port `5000`. Untuk akses dari ESP8266, Flask
dijalankan dengan host `0.0.0.0`.

Dashboard dapat dibuka dari laptop server melalui
`http://127.0.0.1:5000` atau dari perangkat lain yang dapat menjangkau
laptop melalui `http://IP_LAPTOP:5000`.

## 8. Cara Kerja Sistem

### A. Login Admin

Admin membuka halaman web dan masuk menggunakan akun admin yang tersedia
pada konfigurasi aplikasi. Setelah berhasil login, admin diarahkan ke
dashboard.

Pada konfigurasi awal proyek: - Username: `admin` - Password: `admin123`

Kredensial tersebut merupakan akun awal untuk keperluan
prototipe/praktikum. Ganti sebelum penggunaan di lingkungan nyata.

### B. Registrasi Kartu

1.  Admin mengisi nama pemilik dan saldo awal pada dashboard.
2.  Admin memulai proses registrasi.
3.  Sistem menunggu kartu ditempelkan ke reader RFID.
4.  ESP8266 mengirim UID ke Flask.
5.  Server memeriksa apakah UID sudah terdaftar.
6.  Jika UID merupakan kartu baru, dashboard menampilkan UID untuk
    dikonfirmasi.
7.  Setelah admin mengonfirmasi, data kartu disimpan ke database.
8.  Jika saldo awal lebih dari nol, sistem mencatat transaksi saldo
    awal.

Kartu yang sudah terdaftar tidak dapat didaftarkan sebagai kartu baru
dengan UID yang sama.

### C. Pembacaan dan Transaksi Kartu

1.  Kartu ditempelkan ke reader MFRC522.
2.  ESP8266 membaca UID.
3.  ESP8266 mengirim UID dalam format JSON ke endpoint `/rfid`.
4.  Flask mencari UID pada tabel kartu.
5.  Server memeriksa status kartu.
6.  Jika kartu tidak ditemukan, akses ditolak.
7.  Jika kartu berstatus tidak aktif, transaksi ditolak.
8.  Jika kartu aktif, sistem memeriksa apakah kartu sedang memiliki sesi
    parkir terbuka.

Dalam simulasi ini: - Jika belum ada sesi parkir terbuka, sistem
mencatat kendaraan masuk. - Jika sudah ada sesi parkir terbuka, sistem
memproses pembayaran saat kendaraan keluar. - Pembayaran hanya berhasil
jika saldo mencukupi.

Tarif simulasi yang digunakan pada kode saat ini adalah **Rp2.000**.

### D. Top-Up Saldo

1.  Admin memasukkan UID kartu dan nominal top-up.
2.  Server memeriksa kartu dan memastikan statusnya aktif.
3.  Server memvalidasi nominal agar lebih dari nol.
4.  Jika valid, saldo kartu ditambahkan.
5.  Sistem mencatat transaksi top-up ke tabel transaksi.

### E. Aktivasi dan Penonaktifan Kartu

Admin dapat mengubah status kartu melalui dashboard: - **Nonaktifkan:**
kartu tidak dapat digunakan untuk transaksi. - **Aktifkan:** kartu dapat
digunakan kembali selama memenuhi pemeriksaan sistem.

Sistem menolak penonaktifan kartu jika masih terdapat sesi parkir dengan
status `masuk`. Data kartu, saldo, dan riwayat transaksi tetap disimpan;
fitur ini tidak menghapus kartu secara permanen.

## 9. Database

Database menggunakan SQLite dengan nama file `emoney.db`.

  -----------------------------------------------------------------------
  Tabel                               Fungsi
  ----------------------------------- -----------------------------------
  `kartu`                             Menyimpan UID, nama pemilik, saldo,
                                      dan status kartu

  `transaksi`                         Menyimpan catatan saldo awal,
                                      top-up, dan transaksi pembayaran

  `parkir`                            Menyimpan sesi simulasi masuk dan
                                      keluar

  `log_rfid`                          Mencatat pembacaan UID dari reader

  `admin`                             Menyimpan akun admin

  `registrasi_pending`                Menyimpan data sementara saat
                                      proses registrasi kartu berlangsung
  -----------------------------------------------------------------------

Jenis transaksi yang digunakan antara lain: - `saldo_awal` - `topup` -
`parkir_masuk` - `parkir_keluar`

Catatan: `parkir_masuk` merupakan pencatatan kendaraan masuk dan tidak
memotong saldo. Pemotongan saldo dilakukan saat transaksi keluar
berhasil.

## 10. Endpoint Utama

  Endpoint                  Metode      Keterangan
  ------------------------- ----------- -----------------------------------------------
  `/`                       GET         Mengarahkan pengguna ke login atau dashboard
  `/login`                  GET, POST   Login admin
  `/logout`                 POST        Logout admin
  `/dashboard`              GET         Menampilkan dashboard
  `/topup`                  POST        Memproses top-up saldo
  `/rfid`                   POST        Menerima UID dari ESP8266 dan memproses kartu
  `/start-registration`     POST        Memulai registrasi kartu
  `/registration-status`    GET         Memeriksa status registrasi
  `/confirm-registration`   POST        Mengonfirmasi registrasi kartu
  `/cancel-registration`    POST        Membatalkan registrasi
  `/kartu/<id>/status`      POST        Mengaktifkan atau menonaktifkan kartu

Endpoint `/rfid` menerima JSON dengan format:

``` json
{
  "uid": "42 6A 8D 02"
}
```

Endpoint tersebut digunakan perangkat ESP8266 untuk berkomunikasi dengan
server.

## 11. Pengujian Sistem

  -----------------------------------------------------------------------
  No.                     Skenario                Hasil yang diharapkan
  ----------------------- ----------------------- -----------------------
  1                       Membaca kartu RFID      UID terbaca oleh
                                                  ESP8266

  2                       Mengirim UID ke Flask   Server menerima
                                                  permintaan

  3                       Membaca kartu yang      Sistem menolak kartu
                          belum terdaftar         

  4                       Registrasi kartu baru   Data kartu tersimpan

  5                       Membaca kartu aktif     Kartu diproses sesuai
                                                  alur transaksi

  6                       Top-up saldo            Saldo bertambah dan
                                                  transaksi tercatat

  7                       Pembayaran dengan saldo Saldo berkurang sesuai
                          cukup                   tarif

  8                       Pembayaran dengan saldo Transaksi ditolak dan
                          tidak cukup             saldo tidak berubah

  9                       Membaca kartu nonaktif  Transaksi ditolak

  10                      Mengaktifkan kembali    Kartu dapat digunakan
                          kartu                   kembali

  11                      Menonaktifkan kartu     Permintaan penonaktifan
                          saat sesi masih terbuka ditolak
  -----------------------------------------------------------------------

## 12. Batasan Sistem

Proyek ini merupakan prototipe pembelajaran, bukan sistem uang
elektronik komersial.

-   Saldo disimpan di database SQLite pada server, bukan pada chip RFID.
-   UID RFID digunakan sebagai identitas kartu.
-   Transaksi diproses oleh aplikasi Flask.
-   Pembayaran parkir hanya merupakan simulasi penggunaan saldo.
-   Komunikasi perangkat ke server menggunakan HTTP pada jaringan lokal.
-   Sistem belum menerapkan autentikasi khusus perangkat ESP8266 pada
    endpoint RFID.
-   Akun admin awal ditujukan untuk praktikum dan perlu diamankan
    sebelum penggunaan nyata.
-   Sistem belum dirancang untuk menangani skala transaksi dan kebutuhan
    keamanan layanan keuangan sebenarnya.

## 13. Penutup

RFID E-Money Parking System merupakan prototipe untuk mempelajari konsep
dasar uang elektronik berbasis kartu RFID. Melalui proyek ini, dapat
dipahami bagaimana UID kartu dibaca, dikirim ke server, diverifikasi
terhadap database, kemudian digunakan sebagai dasar pemrosesan saldo dan
transaksi.

Simulasi parkir berfungsi sebagai contoh penerapan pembayaran non-tunai.
Fokus utama sistem tetap pada proses identifikasi kartu, pengelolaan
saldo, validasi transaksi, dan pencatatan riwayat pada database.
