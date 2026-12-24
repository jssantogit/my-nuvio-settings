# V2 — segunda auditoria, correções e revalidação (24/12/2026)

## Resultado final
- **19 coleções, 337 pastas, 337 capas e 1.328 consultas efetivamente distintas**. Nenhuma pasta removida ou redesignada; somente oito capas Spotlight atualizadas a partir de suas listas reais.
- Antes: 1.318 fontes, 1.317 distintas no comportamento do aplicativo; 22 consultas TMDB vazias, 10 identidades de keyword inexistentes e aliases BR obsoletos.
- Agora: **1.318/1.318 fontes TMDB retornaram títulos, zero fontes TMDB vazias, zero erros HTTP, zero IDs de gênero/provider/keyword/empresa/rede inválidos na auditoria, zero duplicatas efetivas.** 10 consultas Trakt restantes não foram validadas ao vivo por falta do client ID de leitura; ausência de validação não equivale a falha.
- 24 fontes adicionadas, 8 redirecionadas/consolidadas e 6 retiradas por não existir oferta da mídia no provedor identificado. As 1.407 origens continuam contabilizadas, inclusive 6 origens retiradas explicitamente, sem associação fictícia a outra mídia. [Mapa e ledger](summary.json).
- [Auditoria pós-correção](../collections-v2-post-repair-audit/summary.json) · [CI correções](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51654967955) · [CI reauditoria integral](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51655763292).

## Segunda revisão: achados e correções adicionais
- Star Wars incluía Indiana Jones por usar apenas a empresa Lucasfilm. Agora os filtros de Jedi, Sith, space opera e Star Wars Rebels combinados com Lucasfilm retornaram 18 filmes/especiais e 11 séries do universo.
- MonsterVerse substituiu a keyword genérica monster (439 resultados incluindo Duna e Monstros S.A.) pela keyword oficial 380322: 6 filmes do universo. Godzilla ganhou coleções verificadas Showa, Heisei, Millennium, Reiwa e animação; King Kong clássico preservado.
- Dragon Ball antes 4 filmes, após 21 (original, Z e Super); Pokémon antes 5, após 23 nas coleções verificadas por era; Naruto antes 6, após 11; Star Trek antes 7, após 13. Também adicionados Prometheus/Alien vs Predador, Minions, Como Treinar o Seu Dragão live action e fonte verificada que recupera Bumblebee. São coleções da TMDB efetivamente confirmadas, não promessa de incluir obras sem classificação na metadata.
- Cinema Cult antes apontava MUBI US Popular Movies; movida a lista à curadoria independente com região EUA expressa. Novo catálogo cult tem 241 filmes com keywords reais; recorte cult dos anos 90 confirmado (10 resultados).
- Fox histórica 25 integrada à 20th Century Studios; Disney Pictures 2 separado de Disney Animation 6125; Warner e DreamWorks corrigidos para as divisões reais. Chaves de fontes COMPANY passam a DISCOVER equivalente, com empresa explícita e hash dos filtros, eliminando risco de colisões entre abas.
- As palavras-chave equivocadas e 404 foram corrigidas por entidades verificadas. Exemplo: Telecine 886 filmes, Warner 118 séries animadas, DreamWorks 152 filmes e 72 séries animadas, Leilões agora retorna Trato Feito e Quem Dá Mais?, Crime Real utiliza termos forenses e de casos não resolvidos. Discovery+ preservado com 12 séries via marca parceira; abas de filmes sem oferta foram retiradas. Os 137 resultados pequenos incluem coleções cinematográficas naturalmente curtas; não há abas vazias.
- [Segunda revisão](../collections-v2-second-review/second-pass.json) e [provas de identidade](../collections-v2-second-review/identity-probes.json).

## Listas móveis e Spotlight
- 45 regras de datas: 120/180/365 dias conforme a seção, próximos 365 dias, trimestre atual de anime, envelhecimento relativo das séries consagradas e janelas relativas de categorias específicas. Próximas estreias inclui agora catálogos gerais de filmes, séries e animes.
- [As oito capas Spotlight vivas](../spotlight-live/preview.jpg) foram recriadas no visual aprovado de fonte 68px, usando obras/creditados das listas reais completas, sem repetir a mesma obra como ilustração de duas capas. O workflow atualizado escreve os caminhos efetivamente vinculados, verifica a identidade e só re-renderiza quando a composição da lista muda. [CI Spotlight](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51655563701).
- [Exportação V2 datada](../../exports/collections-v2.json) e [metadata](../../exports/metadata.json) são atualizadas pelo novo workflow de refresh. É o arquivo de distribuição **candidato** no ramo de trabalho. O cron GitHub só opera nativamente após o workflow estar na branch padrão. Foi configurada checagem diária de fallback pelo Dot para executar a rotina enquanto necessária, evitando rodadas duplicadas. Nunca importa no Nuvio automaticamente.
- Capas antigas preservadas; novos caminhos Spotlight -v4-type68-live.webp são estáveis e o export acrescenta token de hash para evitar cache anterior após reimportação. Outros 329 arquivos de capa permanecem intactos.

## Limites ainda existentes
- Trakt: 10 fontes não validadas por ausência de client ID de leitura no repo. Testar no Nuvio com a configuração real. Não são evidência de abas vazias.
- Hide Unreleased Content pode ocultar as próximas estreias. TMDB data de série é primeira estreia, não episódio ou nova temporada; disponibilidade na região BR também não é garantia de streaming. 
- Perfil operacional e main intocados. Validar importação em perfil isolado, listas Trakt, navegação, paginação e cache físico antes de substituir a configuração em uso. O ramo com as URLs de capas deve permanecer disponível até criar uma referência durável de distribuição.
