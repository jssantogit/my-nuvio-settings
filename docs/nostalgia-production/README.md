# Desenhos e Nostalgia — produção V2

João aprovou a TV de tubo com personagens reais e pediu dois refinamentos: afastar aparelho e título, evitar bordas pretas. As 13 pastas foram renderizadas na nova composição, mantendo DejaVu Sans Bold 68 px, formato WebP 1280×720 e paleta distinta para cada pasta.

- O aparelho fica acima e à direita, com separação horizontal calculada para cada título (mínimo observado **76 px**, mínimo exigido 72 px).
- A tela tem exatamente 432×243 (16:9). A arte ocupa toda a tela do tubo, sem letterbox ou bordas pretas introduzidas. As cores originais são preservadas. A moldura do aparelho é intencional, não uma borda do quadro. No caso da Pantera Cor-de-Rosa, foi removida a moldura decorativa de pegadas da arte antiga e o personagem foi centralizado sobre o próprio fundo branco.
- Nenhuma ilustração foi gerada por IA. Cada pasta tem uma obra real separada (TMDB), com obra, ano, ID, URL, SHA-256 e escolhas de enquadramento no manifesto.

[Prévia das primeiras nove](contact-1.jpg) · [Últimas quatro](contact-2.jpg) · [Proveniência e geometria das 13](artwork.json).

A V2 de trabalho aponta para todas as 13 novas capas; as anteriores permanecem no histórico. 140 de 325 capas aprovadas, 185 restantes. As configurações de produção/main estão intactas.

Reproduzir: `python scripts/render-nostalgia-v2.py --root . --output /tmp/nostalgia` (Pillow/NumPy; baixa apenas os caminhos TMDB aprovados no JSON).
