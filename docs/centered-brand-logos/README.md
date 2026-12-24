# Identidade definitiva para marcas

Correção solicitada por João: quando a pasta representa produtora, estúdio ou marca de canal, o **logotipo real é o único elemento da capa**, centralizado, sem título repetido, sem TV, sem moldura e sem enfeites. O fundo escuro extrai um ou dois acentos da paleta cromática do próprio logo; marcas monocromáticas ficam no carvão neutro. Nenhum desenho de marca foi inventado. Marcas combinadas usam os dois emblemas genuínos, quando disponíveis, como lockup central.

As 19 pastas de marca foram corrigidas: dez em Desenhos e Nostalgia e nove em Animação e Família. As três capas por décadas conservam integralmente TV + cenas; as seis temáticas de Animação e Família conservam a cena aberta e título de 68 px. Nada foi removido do histórico. A V2 teve somente as 19 URLs de capa atualizadas, 155/325 capas aprovadas, 170 restantes.

[Desenhos e Nostalgia 1](classic-cartoons-contact-1.jpg) · [2](classic-cartoons-contact-2.jpg) · [Animação e Família 1](animation-family-contact-1.jpg) · [2](animation-family-contact-2.jpg).

[Manifesto de cada marca](artwork.json): paleta derivada das cores visíveis, coordenadas de logo centralizado, hashes, URL dos assets reais. Logo monocromático escuro pode ter polaridade branca para contraste, sem alterar forma. 1280×720 WebP, títulos externos ocultos para não repetir marca.

Reprodução: `python scripts/render-centered-brand-logos.py --root . --output /tmp/centered-logos`, com Pillow, NumPy e Inkscape para a marca SVG DePatie–Freleng. Reaproveita o manifesto de fontes aprovado de brand-animation-production e os assets legados do usuário. A regra deste documento vale para as próximas capas de marcas.
