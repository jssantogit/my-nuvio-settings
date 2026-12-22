"""Export the approved Spotlight V2 concept sheet as separate WebP previews.
Usage: python scripts/render-spotlight-covers.py (requires Pillow).
These are initial illustrative assets; this script does not fetch TMDB artwork.
"""
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "assets/destaques/approved-v2.webp"
OUTPUT = ROOT / "covers/destaques"
TILES = [
    ("spotlight-em-destaque", (8, 14, 594, 327)),
    ("spotlight-diretor-em-destaque", (605, 14, 1191, 327)),
    ("spotlight-artista-em-destaque", (8, 338, 594, 650)),
    ("spotlight-saga-em-destaque", (605, 338, 1191, 650)),
    ("spotlight-pulso-cultural", (8, 661, 594, 973)),
    ("spotlight-cinema-de-prestigio", (605, 661, 1191, 973)),
    ("spotlight-lendas-do-cinema", (8, 983, 594, 1297)),
    ("spotlight-sessao-nostalgia", (605, 983, 1191, 1297)),
]

def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with Image.open(BOARD) as source:
        if source.size != (1199, 1312):
            raise ValueError("Unexpected design sheet dimensions")
        for ident, box in TILES:
            # Fit 16:9 without stretching. Preview source has a smaller native resolution.
            cover = ImageOps.fit(source.crop(box).convert("RGB"), (1280, 720), Image.Resampling.LANCZOS)
            cover.save(OUTPUT / f"{ident}-v2.webp", "WEBP", quality=89, method=6)
            with Image.open(OUTPUT / f"{ident}-v2.webp") as check:
                assert check.size == (1280, 720) and check.format == "WEBP"

if __name__ == "__main__":
    main()
