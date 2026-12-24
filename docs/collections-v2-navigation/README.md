# Organização das abas — feedback do smoke 24/12/2026

O problema relatado por João era a sobreposição lógica, não a aba Tudo: um gênero aparecia novamente dentro da própria pasta em vários rankings, e rótulos técnicos longos/diferentes pareciam sinônimos. Preservamos `showAllTab` e a aparência/metadata de todas as capas e coleções. A interface usa um rótulo por fonte; cada fonte restante tem um nome significativo, único na pasta e com no máximo 28 caracteres.

- 347 pastas, 19 coleções; 1.336 → 1.264 fontes, 72 consolidadas, 24 consultas tornadas mais abrangentes para preservar a cobertura anterior, 857 rótulos clarificados, 248 pastas revisadas.
- Climas e Temas, Franquias e Universos, Cinema e Streaming, Redes e Canais de TV e Estúdios e Canais de Animação em A–Z. As demais coleções conservam prioridade/editorial ou cronologia; nomes de pessoas e países dentro dos agrupamentos ordenados quando pertinente.
- Exemplos:
  - Ação e aventura: quatro critérios de filmes, quatro de séries e duas categorias de anime. As quatro variantes específicas de Aventura foram redirecionadas para o catálogo geral.
  - Animes recentes: Temporada atual, Séries recentes e Filmes recentes. Três variantes do mesmo recorte temporal por gênero foram consolidadas.
  - Para toda a família: oito abas, com critérios gerais e um recorte de aventura/fantasia. Ghibli permanece apenas no respectivo estúdio; não há recorte de produtora duplicado em Anime.
  - Romance, Fantasia, Guerra, Viagem no tempo, Adolescentes e escola, Demônios e ocultismo e outras pastas receberam consolidações por escopo, sem criar novas pastas.

| Coleção | Pasta | Antes | Depois |
|---|---|---:|---:|
| Séries | Séries consagradas | 8 | 4 |
| Anime | Animes recentes | 6 | 3 |
| Anime | Melhores avaliados | 4 | 2 |
| Anime | Filmes de anime | 4 | 3 |
| Anime | Clássicos de anime | 6 | 5 |
| Anime | Isekai e mundos de jogo | 7 | 5 |
| Anime | Artes marciais e torneios | 6 | 5 |
| Anime | Vida escolar | 6 | 5 |
| Ásia e Doramas | K-dramas | 5 | 4 |
| Animação e Família | Para toda a família | 17 | 8 |
| Documentários | Biografias | 10 | 6 |
| Programas de TV | Casas e reformas | 4 | 3 |
| Programas de TV | Carros, oficinas e máquinas | 4 | 3 |
| Programas de TV | Game shows | 7 | 4 |
| Climas e Temas | Ação e aventura | 14 | 10 |
| Climas e Temas | Adolescentes e escola | 6 | 4 |
| Climas e Temas | Anti-heróis e vigilantes | 4 | 2 |
| Climas e Temas | Apocalipse e fim do mundo | 4 | 2 |
| Climas e Temas | Demônios e ocultismo | 5 | 2 |
| Climas e Temas | Deuses e mitologia | 5 | 2 |
| Climas e Temas | Fantasia | 15 | 13 |
| Climas e Temas | Guerra | 8 | 7 |
| Climas e Temas | Máfia e crime organizado | 5 | 4 |
| Climas e Temas | Magia e bruxaria | 5 | 3 |
| Climas e Temas | Pós-apocalipse | 4 | 2 |
| Climas e Temas | Romance | 17 | 14 |
| Climas e Temas | Viagem no tempo | 4 | 3 |
| Climas e Temas | Vingança | 5 | 2 |
| Climas e Temas | Zumbis e infectados | 4 | 2 |
| Cinema Brasileiro | Animação brasileira | 5 | 4 |
| Cinema Brasileiro | Programas brasileiros | 4 | 3 |
| Cinema e Streaming | Disney | 11 | 10 |
| Estúdios e Canais de Animação | Nickelodeon | 6 | 4 |

[Índice completo de abas](TAB_INDEX.md) · [Plano](plan.json) · [Rastreabilidade](source-ledger.json) · [Resumo](summary.json).

**Validação:** [CI funcional verde](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51662778355), 1.254/1.254 TMDB OK, 10 Trakt não testadas (client ID indisponível), zero vazias, zero erros/duplicatas efetivas, zero referências inválidas. 42 regras móveis com teste de virada do ano; 1.407 origens rastreadas (1.401 ativas, as 6 retiradas historicamente). Todas as capas 347 e metadados de coleções mantidos. [Auditoria](../collections-v2-navigation-live-audit/summary.json). A estrutura foi publicada na branch de desenvolvimento, sem alterar Main ou perfil Nuvio.

[Export atual](../../exports/collections-v2.json). Se a ordem de Home já estiver salva no app, Reordenar Catálogos pode continuar necessário; a ordenação interna de pastas está no JSON. Backup antes de Replace.
