# Lentera Motion — Studio Dakwah Reels 9:16

Studio pembuatan video pendek motivasi & dakwah vertikal (`9:16`, `720×1280`) yang berjalan di browser tanpa biaya token wajib.

## Fitur Utama
- **Mode Lokal (0 Token) & Opsional Gemini AI**: Penyusunan naskah otomatis sesuai target durasi (`30 dtk` / 6 scene hingga `2 mnt` / 20 scene).
- **5 Gaya Visual Kanvas HTML5 2D**: *Felt Meja Hangat* (9fps stop-motion), *Paper Cutout Scrapbook*, *Modern Flat Minimalis*, *Blueprint Gambar Teknik*, dan *Siluet Senja Tenang*.
- **Audio & Mixer Lengkap**: Musik latar harmoni, 8 suasana latar (*Ambience*), dan SFX berbasis Web Audio API yang langsung terekam ke file `.webm`.
- **Narasi Suara**: Mendukung rekaman mikrofon langsung, upload audio (`MP3/WAV/M4A/OGG`), Web Speech API, serta **Edge Neural TTS gratis** saat dijalankan lewat `server.py`.

## Menjalankan Secara Lokal (Dengan Edge TTS Gratis)
```bash
pip install edge-tts
python server.py
```
Lalu buka `http://localhost:8095/`.

## Hosting Statis (Cloudflare Pages)
File `index.html` dapat di-deploy langsung sebagai situs statis ke Cloudflare Pages (Mode Lokal, Gemini AI opsional, Musik/Ambience/SFX, Rekam/Upload Audio, dan Export `.webm` tetap berfungsi penuh di browser).
