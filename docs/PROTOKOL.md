# Üretim protokolü

Kanalda yalnızca uzun video var (10–15 dk, 1920x1080, 30 fps). Shorts üretilmez. Yayını kanal sahibi elle yapar.
Sıra ve durum: `catalog/episodes.json` (`python catalog_db.py list`). Hazırlık aşaması atlanamaz; biten bölüm yeniden üretilmez.

| # | Aşama | Nerede | Durum |
|---|---|---|---|
| 1 | Trend ve rakip analizi | `experiments/<slug>/research.json` | Araştırılıyor |
| 2–3 | Konu ve deney kuralları | katalog kaydı, `rules.json` | Araştırılıyor |
| 4–6 | Motor, simülasyon, olay kayıtları | `worldlab/sim`, `runs/<slug>/sim` | Simülasyon çalışıyor |
| 7–8 | Senaryo ve sahne planı | `full.json` (her iddia `claims` ile sınanır) | Senaryo hazırlanıyor |
| 9–10 | Karakter, çevre, 3D sahneler | `shots.py` | Görseller üretiliyor |
| 15–16 | Thumbnail, başlık, açıklama, etiketler | `thumb.py`, `thumb.json`, `full.meta.json` | Render sırasında |
| 10 | Tam çözünürlükte render | GitHub Actions, 20 makine | Render alınıyor |
| 11–14 | Ses, müzik, altyazı, montaj | `worldlab/audio`, `worldlab/edit` | Montaj yapılıyor |
| 18 | Kalite kontrol (kalan video teslim edilmez) | `worldlab/qc/check.py` | Kalite kontrolde |
| 19 | Yayın paketi, elle planlama | taslak release | Yayına hazır → Planlandı → Yayımlandı |
| 20 | Performans analizi, her 5 yayında bir | `catalog/performance.json`, `review.py` | Performans analiz edildi |

17. aşama (Shorts) kanal sahibinin kararıyla kaldırıldı.
