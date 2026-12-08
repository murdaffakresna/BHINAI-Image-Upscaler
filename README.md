# Gambar HD

Aplikasi desktop Windows untuk mengolah satu atau banyak gambar menjadi ukuran Full HD atau ukuran piksel pilihan. Gambar diproses secara lokal.

## Menjalankan

1. Pasang Python 3.10 atau lebih baru dari [python.org](https://www.python.org/downloads/). Saat pemasangan, aktifkan opsi **Add Python to PATH**.
2. Untuk halaman BHINAI yang memakai Upscayl, klik dua kali `run-bhinai.bat`. Skrip membuka halaman dan menjalankan penghubung lokal ke Upscayl.
3. Aplikasi desktop lama masih dapat dibuka dengan `run.bat`.

## BHINAI + Upscayl

Halaman browser mengirim gambar ke layanan lokal di `127.0.0.1` yang memanggil Upscayl CLI dan model yang sudah terpasang di `C:\Program Files\Upscayl`. File gambar tidak dikirim ke layanan cloud. Tutup proses `upscayl_server.py` untuk menghentikan penghubung lokal.

Model yang tersedia pada pilihan BHINAI berasal dari model bawaan Upscayl: High Fidelity, Standard, Digital Art, Remacri, Ultramix Balanced, dan Ultrasharp. Ketersediaannya mengikuti versi Upscayl yang dipasang.

## Menggunakan AI upscaler (opsional)

1. Unduh arsip Windows dari [rilis resmi Real-ESRGAN ncnn Vulkan](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan/releases).
2. Ekstrak seluruh arsip ke satu folder. Simpan file executable bersama folder model yang disertakan dalam arsip.
3. Di aplikasi, centang **Gunakan AI Real-ESRGAN bila tersedia**, lalu pilih `realesrgan-ncnn-vulkan.exe`.
4. Tekan **Proses gambar**.

Model `realesrgan-x4plus` dipakai untuk foto umum. Untuk gambar anime atau ilustrasi, pilih model anime pada kode aplikasi terlebih dahulu jika ingin mengubah model default.

Tanpa AI, aplikasi memakai Lanczos dan penajaman ringan. AI dapat merekonstruksi detail yang tampak masuk akal, tetapi detail pada sumber yang sangat kecil atau buram tidak selalu dapat dipulihkan secara akurat.

## Pengaturan

- **contain** menjaga seluruh gambar dan menambahkan ruang kosong gelap bila rasio berbeda.
- **crop** memenuhi kanvas dengan memotong bagian tepi.
- **stretch** memenuhi kanvas dengan mengubah rasio.
- Hasil disimpan sebagai PNG di folder hasil, dengan akhiran `_HD`.

## Lisensi

Kode antarmuka toolkit ini disediakan apa adanya. Real-ESRGAN adalah proyek pihak ketiga dengan lisensi dan ketentuan tersendiri; lihat repositori resminya sebelum distribusi.
