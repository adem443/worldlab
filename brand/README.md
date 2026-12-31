# Othercosm brand kit

| File | What it is |
|---|---|
| `channel.json` | The single source for name, description, keywords, playlists and settings |
| `MARKA_REHBERI.pdf` | Brand guide: idea, symbol, colour, type, thumbnails |
| `ISIM_ARASTIRMASI.md` | Name research |
| `KURULUM.md` | Setup steps from a phone |
| `TRAILER.md` | Channel trailer concept and script |
| `assets/` | Profile picture, logos, watermark, banner, editable SVG |
| `src/` | The code that draws all of it |

Rebuild: `python -m brand.src.planet P.png && python -m brand.src.assets P.png && python -m brand.src.guide`
Thumbnail: `python -m worldlab.render.still EP && python -m brand.src.thumb EP`
Upload text: `python -m brand.src.metadata EP full`
