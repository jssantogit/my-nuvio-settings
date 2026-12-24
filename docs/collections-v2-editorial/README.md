# Collections V2 — revisão após smoke de 24/12/2026

João aprovou a revisão de hierarquia e novas capas após testar a primeira V2. A exportação mantém 19 coleções, passando de 337 a 347 pastas e de 1.328 a 1.336 fontes distintas. IDs não afetados e seus assets permanecem intactos. 22 capas fixas novas/adaptadas e uma Spotlight renomeada; seis das 22 foram posteriormente refinadas com alternativas reais inspecionadas. As outras 324 capas foram preservadas.

## Navegação
- Filmes (7): lançamentos recentes, lançamentos no streaming, mais populares, melhores avaliados, próximas estreias, grandes sucessos (quantidade de votos), clássicos consagrados.
- Séries (8): estreias recentes, lançamentos no streaming, mais populares, melhores avaliadas, próximas estreias, séries consagradas, minisséries e novelas.
- Descobrir (7): pérolas fora do circuito, independente/autoral, cult, redescobertos, cinema mundial fora do radar, estreias de diretores, prêmios e festivais.
- Destaques: oito listas originais, The Headliner 8687275 agora Seleção editorial; sem pin. Filmes e Séries primeiro; Descobrir e Destaques posições 10 e 11.
- Faroeste/Música e musicais para Climas e Temas; novas estreias de anime e animação e lançamentos de documentários na seção pertinente.
- [Plano e roteamento explícito](plan.json), [lineage](source-ledger.json), [comparação](summary.json), [metadados de keywords](keyword-probes.json), [checagem dirigida real](targeted-live-checks.json).

## Validação
[Build e revisão de todas as fontes](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51659880073): 1.326/1.326 TMDB OK, zero vazias/erros, zero duplicatas efetivas, zero gêneros/provedores inválidos e zero falhas de metadados. 10 fontes Trakt preservadas e não testadas via API (client ID não configurado); verificar no aplicativo. 45 regras móveis continuam ativas, com teste de virada de ano. 1.407 origens rastreadas, 1.401 ativas e 6 retirements históricos; 18 consultas novas e 10 redirecionadas. [Auditoria](../collections-v2-editorial-live-audit/summary.json).

As capas usam 1280×720 WebP, tipografia 68px, composição sem ícone de sinal, fotos/stills genuínos e arte de personagem autêntica anteriormente avaliada. [Prévia Filmes](hub-movies.jpg), [Séries](hub-series.jpg), [Descobrir](hub-discover.jpg), [seleção de recortes](selected-refinements.json), [manifesto](artwork.json). [Spotlight](../spotlight-live/preview.jpg).

## Importação segura
[Export atualizado](../../exports/collections-v2.json), [gerenciador web](https://nuvio.tv/account/collections): exportar backup antes de Replace, validar 19 coleções/347 pastas. O código NuvioTV 1.1.1 em [HomeViewModelCatalogUtils.kt](https://github.com/NuvioMedia/NuvioTV/blob/1.1.1/app/src/main/java/com/nuvio/tv/ui/screens/home/HomeViewModelCatalogUtils.kt) mostra que a ordem da home já salva pode ter precedência sobre a ordem das coleções; se a TV mantiver a ordenação anterior, use Reordenar Catálogos. A opção global de ocultar não lançados pode ocultar próximas estreias. Estreias de TV medem primeira exibição; lançamentos no streaming usam data de estreia e disponibilidade BR, não a data de catalogação no serviço. Mais populares é popularidade, não trending temporal. Pérolas fora do circuito usa tags e avaliações, não afirma um teto de votos que o Nuvio não suporta. A versão anterior permanece acessível no commit 1919004e4726d73a9edd41a8e61326ea5e3a8ddf. Nenhuma alteração de perfil ou main realizada.
