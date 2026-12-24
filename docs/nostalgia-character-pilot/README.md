# Desenhos e Nostalgia — piloto com personagens reais

Três opções visuais para três pastas. Este piloto não altera as capas operacionais da coleção. Todas as imagens são recortes **reais de arte da TMDB**, sem ilustração gerada. 1280×720, DejaVu Sans Bold de 68 px, fundo escuro com acentos suaves por pasta. Não há fade ou filtro sobre os personagens; o enquadramento original é preservado.

[Prévia comparativa](preview.jpg)

| Coluna | Variante | Composição |
|---|---|---|
| 1 | TV de tubo | Tela CRT, imagem em cores originais, borda e controles discretos; recomendação para identidade nostálgica. |
| 2 | Fotograma de animação | Molduras sobrepostas como cels de animação, quadro real em primeiro plano. |
| 3 | Panorama | Quadro amplo, sem objeto físico; cantos gráficos discretos. |

Artes escolhidas, identificadas e preservadas em [selected-sources.json](selected-sources.json): Pato Lucas e Pernalonga em The Looney, Looney, Looney Bugs Bunny Movie (1981), turma do Scooby-Doo, Where Are You! (1969) e The Powerpuff Girls (1998). [Candidatos originais](source-candidates.jpg) e [proveniência TMDB](source-candidates.json). A CI de obtenção das imagens reais foi concluída com sucesso. Para reprodução, baixar as três URLs TMDB `https://image.tmdb.org/t/p/w1280<backdrop_path>` descritas no JSON como `warner.jpg`, `hanna.jpg`, `cn.jpg` ao lado de render-preview.py; executar com Pillow e NumPy.

Aguardando aprovação da composição antes de renderizar as 13 pastas.