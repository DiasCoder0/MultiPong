# 🎮 MULTI PONG  DELUXE

Pong game modern dengan OpenGL rendering, 3 map, 3 level AI, dan BGM prosedural.

## Cara Menjalankan

```bash
python main.py
```

## Kontrol

| Tombol | Aksi |
|--------|------|
| `W` / `S` | Gerak paddle naik / turun |
| `←` / `→` | Ganti map (di menu) |
| `1` / `2` / `3` | Pilih Easy / Medium / Hard (di menu) |
| `Enter` | Mulai / Restart game |
| `ESC` | Kembali ke menu / Keluar |
| `M` | Mute/unmute BGM |

## Maps

| Map | Tema | Warna Paddle |
|-----|------|-------------|
| **NEON CITY** | Cyberpunk grid biru gelap | Cyan vs Magenta |
| **LAVA CAVE** | Gua lava merah menyala | Orange vs Kuning |
| **ARCTIC VOID** | Tundra es biru | Ice Blue vs Lavender |

Paddle dan bola secara otomatis menyesuaikan warna tema setiap map.

## Tingkat Kesulitan AI

| Level | Perilaku AI |
|-------|-------------|
| **Easy** | Reaksi lambat, banyak error, tidak prediktif |
| **Medium** | Seimbang, sedikit prediksi arah bola |
| **Hard** | Prediksi lintasan bola penuh, hampir tak bisa dikalahkan |

## Fitur

- **OpenGL rendering** – glow, gradient paddle, specular ball, alpha blending
- **3 map** dengan background animasi berbeda (grid neon, lava pulse, arctic sparkle)
- **AI prediktif** – Hard AI menghitung posisi bola di masa depan berdasarkan bouncing
- **BGM prosedural** – melodi sintetis berbeda per map, beda lobby vs in-game
- **Particle explosion** saat benturan dan gol
- **Ball trail** dengan alpha fade
- **Color cycling** bola setiap benturan
- **Dynamic ball speed** – makin lama rally, makin cepat bola

## Requirements

```bash
pip install pygame PyOpenGL PyOpenGL_accelerate
```
