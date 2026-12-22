# Destaques — geração com imagens reais

O script `scripts/render-spotlight-tmdb.py` usa os oito IDs públicos de listas da configuração de teste e baixa imagens reais do TMDB. Os créditos de filmes são usados para encontrar um diretor/artista recorrente; quando não há atribuição inequívoca suficiente, utiliza apenas imagens das obras. Não há preenchimento com arte gerada. Metadados de proveniência são registrados em `docs/spotlight-artwork.json` após a primeira execução bem-sucedida.

O fluxo roda no push da branch de teste, ou manualmente, utilizando a secret `TMDB_API_KEY`. Não é necessário transmitir ou versionar a chave. A rotina não modifica a configuração principal. A execução é integral: se uma lista estiver vazia ou a API falhar, nenhuma capa nova será enviada.

Os arquivos iniciais eram recortes ilustrativos do protótipo aprovado e serão substituídos somente depois da execução bem-sucedida do gerador. A renovação periódica em produção será habilitada depois da validação visual e de cache. As listas são de terceiros (Kaptain), não listas controladas por este repositório.

This product uses the TMDB API but is not endorsed or certified by TMDB. Artwork and metadata are provided via [TMDB](https://www.themoviedb.org/). Attribution/branding should be included in the final published integration.
