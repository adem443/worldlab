# Kanal kurulumu (telefondan)

API kanal adını, kullanıcı adını ve profil resmini değiştiremiyor. Bu adımları kanal sahibi yapar.

## 1. Senin yapacakların
1. YouTube uygulamasında yeni kanal aç. **Ad:** Othercosm. **Kullanıcı adı:** @othercosm (doluysa @watchothercosm).
2. **Profil resmi:** `assets/profile_800.png`
3. **Kanal doğrulama:** youtube.com/verify adresinde telefon numaranla doğrula. Özel kapak ve 15 dakikadan uzun video için gerekir.
4. **Ülke:** gerçek ikamet ülken. Ödeme ve kimlik bilgilerin de gerçek olmalı.

## 2. Yayın elle yapılıyor
Kanal sahibi videoları kendisi yükler ve planlar. Her bölüm için hazır paket teslim edilir: video, altyazı, kapak, başlık, açıklama ve etiketler. Banner, filigran, anahtar kelimeler ve oynatma listeleri de Studio'dan elle eklenir; metinleri `channel.json` içinde. YouTube bağlantısı ve gizli anahtar gerekmez. `youtube_setup.py`, `upload.py` ve `channel.yml` bu yüzden kullanılmıyor; kendiliğinden çalışmazlar.

## 3. Studio'da elle bakılacak ayarlar
| Ayar | Değer |
|---|---|
| Hedef kitle | "Hayır, çocuklara özel değil". Her videoda ayrıca kontrol et: çizgi figürler YouTube'un baktığı etkenlerden biri |
| Kategori | Science & Technology |
| Video, başlık, altyazı dili | İngilizce |
| Lisans | Standart YouTube Lisansı |
| Varsayılan görünürlük | Özel |
| Yorumlar | Açık; uygunsuz olabilecekler incelemeye alınır |
| Otomatik bölümler | Kapalı; bölümler açıklamada hazır geliyor |
| Altyazı | Senaryodan üretilen dosya yüklenir |
| Bildirim | Uzun videoda açık, Shorts'ta kapalı |
| Değiştirilmiş içerik beyanı | Hayır: gerçek sanılamayacak animasyon. Her videoda yeniden bak |
| Ana sayfa | Sıralama `channel.json` içinde. Bir liste 3 videoya ulaşınca bölümü eklenir |

## Para kazanma uyarısı
YouTube "seri üretim, kalıp, tekrarlayan" içeriği para kazanmaya uygun bulmuyor. Bu yüzden her bölümün deneyi, senaryosu, sahneleri ve kapağı farklı olmalı. Hazır olmayan bölümü sırf her gece yayın olsun diye çıkarmak kanala zarar verir.
