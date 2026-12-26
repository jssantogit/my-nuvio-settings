"""Render Spotlight V2 using real TMDB list items and official images.
TMDB_API_KEY: v3 API key or v4 read access bearer token. No secrets written.
"""
import argparse
import collections
import io
import json
import os
from pathlib import Path
import tempfile
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
W, H = 1280, 720
STYLES = {
    "spotlight-em-destaque": ("feature", (35, 40, 52)),
    "spotlight-diretor-em-destaque": ("director", (35, 32, 30)),
    "spotlight-artista-em-destaque": ("actor", (45, 34, 50)),
    "spotlight-saga-em-destaque": ("triptych", (21, 40, 46)),
    "spotlight-pulso-cultural": ("collage", (54, 36, 33)),
    "spotlight-cinema-de-prestigio": ("prestige", (32, 31, 34)),
    "spotlight-lendas-do-cinema": ("legend", (34, 34, 32)),
    "spotlight-sessao-nostalgia": ("archive", (32, 34, 47)),
}
def download(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} em recurso TMDB") from None
    except urllib.error.URLError:
        raise RuntimeError("Falha de rede ao consultar TMDB") from None

class TMDB:
    def __init__(self, key):
        if not key: raise RuntimeError("Secret TMDB_API_KEY não configurada")
        self.key = key.strip()
        self.cache = {}
    def get(self, path, **params):
        headers = {"Accept": "application/json"}
        if len(self.key) > 64 or self.key.count(".") == 2:
            headers["Authorization"] = f"Bearer {self.key}"
        else:
            params["api_key"] = self.key
        url = "https://api.themoviedb.org/3/" + path + "?" + urllib.parse.urlencode(params)
        if url not in self.cache:
            self.cache[url] = json.loads(download(url, headers))
        return self.cache[url]
    def art(self, path):
        if not path or not path.startswith("/") or "/" in path[1:]:
            raise ValueError("Caminho de imagem TMDB inválido")
        data = download("https://image.tmdb.org/t/p/w1280" + urllib.parse.quote(path, safe="/"))
        with Image.open(io.BytesIO(data)) as im:
            return im.convert("RGB")

def base_gradient(color):
    # Smooth restrained gradient with a fixed dark typography region.
    base=Image.new("RGB",(W,H))
    d=ImageDraw.Draw(base)
    for x in range(W):
        t=(x/(W-1))**1.6
        rgb=tuple(round(15+(c-15)*t) for c in color)
        d.line((x,0,x,H),fill=rgb)
    return base

