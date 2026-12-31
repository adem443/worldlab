# worldlab — simülasyon belgeseli üretim hattı

`sim → voice → score → render → edit → qc` — hepsi kod, ücretli API yok, stok görüntü yok.

    bash setup.sh
    python pipeline.py pilot_island teaser        # yarıda kesilirse aynı komut kaldığı kareden devam eder
    python -m unittest discover tests

| Klasör | İş |
|---|---|
| `worldlab/sim` | arazi, hidroloji, ajan tabanlı uygarlık, çok tohumlu topluluk koşusu |
| `worldlab/story` | olay kaydından doğrulanmış gerçekler; senaryodaki her sayı buradan denetlenir |
| `worldlab/render` | Blender/Cycles: malzeme, prop, karakter, ada, zemin seti |
| `worldlab/audio` | Kokoro seslendirme; sıfırdan sentezlenen müzik ve efektler |
| `worldlab/edit` | renk, HUD, altyazı, geçiş, −14 LUFS mastering, SRT |
| `worldlab/qc` | yayın kapısı: siyah/donuk/bozuk kare, senkron, ses, anlaşılırlık, iddia denetimi |
| `experiments/<bölüm>` | kural seti, çekimler, senaryo |

## Otomatik üretim
Her gece 23:00'ten (TR) sonraki ilk tetik `catalog/episodes.json`'daki sıradaki hazır bölümü 20 makinede üretir ve videoyu **Releases**'a taslak olarak koyar. YouTube'a yükleme yapılmaz. Elle başlatma: Actions → worldlab-video → Run workflow. `smoke/…` dalına yapılan push küçük bir uçtan uca deneme çalıştırır.

Yeni bölüm = yeni `rules.json` + `shots.py` + senaryo. Henüz yok: YouTube yükleme, performans analizi, thumbnail/metadata, Shorts, otomatik senaryo yazımı.
