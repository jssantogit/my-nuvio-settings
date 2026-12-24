# Auditoria funcional — Collections V2, 24/12/2026

**Resultado:** estrutura e distribuição visual válidas, mas a configuração precisa de uma etapa de correção funcional antes de substituir o perfil em uso. Esta revisão não alterou os filtros, as pastas, as capas ou o perfil operacional.

## 1. Evidência e cobertura

- 19 coleções, 337 pastas, 1.318 fontes declaradas. A configuração é idêntica à versão reorganizada (blob `2730e6310c7c488a8aef33ceea36f18790c31419`).
- 1.307 fontes TMDB consultadas na API real: **1.285 com títulos**, **22 vazias** (todas HTTP 200), zero erros HTTP nas consultas do catálogo. 11 fontes Trakt não foram testadas ao vivo porque não há client ID de Trakt configurado no workflow; isso não prova indisponibilidade. As 1.318 fontes representam 1.317 consultas efetivas (uma repetição Trakt).
- 519 referências públicas de imagem (389 URLs distintas) responderam HTTP 200 anonimamente: 337 capas, 17 backdrops de seção, 124 backdrops de pasta e 41 logos. Os URLs das novas capas ainda dependem do ramo de trabalho; preparar ref durável antes de excluir/renomear a branch.
- Conferido o código do importador, resolvedor e interface de coleções do NuvioTV no commit [2918484](https://github.com/NuvioMedia/NuvioTV/commit/29184842c62eedffd60082ff250f060303b7492e), com parâmetros reais da API, incluindo região BR e sem recorrer à instalação de addons. O teste não é importação nem playback no dispositivo.
- Evidências: [resumo ao vivo](summary.json), [CSV das fontes](sources.csv), [identidades TMDB](identity-metadata.json), [diagnósticos e candidatos testados](targeted-diagnostics.json), [créditos e destaques](role-and-spotlight.json). [CI geral](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51643540674), [CI de diagnóstico](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51644992524), [CI de créditos e Spotlight](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51645362535).

## 2. Problemas confirmados e correções a priorizar

### P0 — Fontes vazias / estúdios incorretos

| Grupo | Abas vazias | Evidência e correção proposta, já testada |
|---|---:|---|
| Telecine | 6 | Provider 227 não consta no catálogo BR atual. ID 2156, Telecine Amazon Channel, retornou 886 filmes populares, 697 melhores e 796 recentes por data; as três abas TV permanecem vazias. Manter somente filmes e identificar que a metadata é do canal parceiro. |
| Discovery+ | 4 | 520 não consta no diretório BR; 584 é Discovery+ Amazon Channel, retornou 12 séries (2 melhores, 4 recentes). Nenhuma aba de filmes foi recuperada. Preservar a identidade, não inventar filmes. |
| Warner Bros. | 3 | 17 é Warner Bros. Entertainment e 174 é Warner Bros. Pictures, não a divisão de animação televisiva. Warner Bros. Animation 2785 e Warner Bros. Cartoons 8298 retornaram 118 séries populares, 72 melhores e 84 recentes. Evitar duplicar duas abas com a mesma consulta após a correção. |
| DreamWorks | 3 | ID 7 é DreamWorks Pictures; a aba de séries retornou somente Band of Brothers. As divisões de animação 521 e 42141, com gênero animação, retornaram 152 filmes populares e 72 séries populares. É a identidade pretendida na seção de animação. Deduplicar abas equivalentes. |
| Illumination | 2 | Só existem 2 séries de animação relacionadas (Who's Who? e Saturday Morning Minions); remover o piso recupera as duas, mas não cria variedade. Uma aba de séries é mais honesta que três praticamente iguais. |
| Natureza e planeta | 3 | IDs inexistentes e termos errados. Animal Planet, rede 91 verificada, e keywords reais recuperaram vet/resgate (5), predadores/oceanos (3) e melhores (4); a seleção ampla de vida selvagem pode complementar sem fingir que é da emissora. |
| Leilões | 1 | Os dois IDs da aba Leilões e depósitos são inexistentes. Keywords de leilão reais recuperaram 6 séries, inclusive Quem Dá Mais? e Auction Hunters. |

Five provider aliases em desuso ou não listados para BR: 9, 384, 2616, 227, 520. Prime 119|2100, HBO Max 1899|1825 e Paramount 531|2303|582 foram testados com resultado; canais parceiros só devem ser incluídos quando apropriados. A região BR está correta nas 80 consultas de disponibilidade. Nuvio envia `flatrate|free|ads|rent|buy`, portanto presença na lista não equivale a assinatura ou reprodução garantida.

### P0 — Consultas que retornam conteúdo errado

A API respondeu 200, mas o tema não era respeitado. Há 10 IDs de keyword com HTTP 404, referenciados por 19 fontes; outros existem, mas têm significado incorreto. Exemplos testados:

- **Carros, oficinas e máquinas** usava homicídio, cofre e esqui aquático. A consulta de engenharia retornava Dateline, Snapped e Investigação Criminal. Com keywords verificadas de engenharia/tecnologia/máquinas, retornou 50 resultados incluindo Os Caçadores de Mitos. Oficinas recuperou 18 resultados com termos automotivos.
- **Leilões** usava woman director e uma aba sem keyword que retornava Running Man, Raw e Jeopardy. Termos de antiguidades/colecionismo/leilão testados: 13, 6 e 8 resultados respectivamente.
- **Sociedade e política** usava sports e dois IDs 404. Retornava Fórmula 1, NBA e WWE. Com política, direitos humanos e questões sociais, 117 filmes, 32 séries e 56 melhores; amostras relevantes incluem A 13ª Emenda e The Family.
- **Natureza** usava amusement park, communication e psychotherapy. A aba Vida selvagem da fonte Animal Planet retornava Por Trás da Diversão. Corrigir com rede 91 e termos reais.
- **Crime real** usava symbiote e space opera em duas abas, e serial killer como sinônimo de caso não resolvido; propostas testadas para true crime, cold case, unsolved murder, crime investigation e forensic science. Refinar as abas de casos não resolvidos usando termos específicos, não OR com true crime genérico.
- **Cultura e viagens**, **Guerra e conflitos** e **Sociedade e política** possuíam abas recentes genéricas de gênero 99 que ignoravam o tópico. Acrescentar a restrição temática nas datas. National Geographic Ciência e exploração usava love triangle e deve trocar por ciência/exploração.
- **Godzilla e MonsterVerse** usava keyword monster (439 filmes genéricos, incluindo Duna/Monstros S.A.). Kaiju/giant monster diminuiu para 124, mas ainda não é uma saga exclusiva; não substituir automaticamente pelas coleções 1837010 (vazia) ou 1767969 (somente Kong: A Ilha da Caveira). Precisamos de curadoria de obras verificadas ou listas específicas distintas.
- **Terror asiático**: `withOriginalLanguage=ja|ko|th|id|zh` retornou amostras coerentes multilíngues, portanto não é erro de sintaxe. A inclusão de animação horror é uma questão editorial, não falha técnica. Os IDs de gêneros usados foram reconhecidos.

### P1 — Redundância real e chaves de abas

O Trakt 34816558, TV, rank desc aparece tanto em Prêmios (Globo de Ouro · Minissérie) como em Séries (Minisséries premiadas). O campo tmdbSourceType=DISCOVER no segundo é ignorado pelo importador Trakt: mesmo catálogo efetivo. Recomendo manter um único acesso temático conforme preferência, documentando a migração sem descartar sua origem.

O resolvedor de Nuvio inclui o hash dos filtros na chave de DISCOVER, mas não na chave de COMPANY; há três pares internos potencialmente conflitantes com mesmo ID/mídia/ordenação e filtros diferentes (Disney, DreamWorks, Ghibli). Converter em DISCOVER com withCompanies explícito mantém o contrato de filtros e diferencia as chaves, ou consolidar as abas equivalentes. A colisão é risco comprovado no código, não defeito visual confirmado no aparelho. 14 fontes COMPANY com sortBy=original retornaram HTTP 200; testes de popularity.desc explícito deram os mesmos totais, com as primeiras 10 obras iguais em 13/14, uma diferença em DC. Preferir ordenação suportada.

### P2 — Curadoria e resultados pequenos

Há 123 fontes não vazias com menos de 10 itens, 56 das quais são coleções de filmes de franquias: naturalmente curtas. Não reduzir todos os pisos de votos cegamente; avaliar somente nichos com oferta real e abas redundantes. As fontes "Recentes" sem datas fixas, quando ordenadas por estreia, continuam móveis, porém não são uma janela de últimos N dias. Algumas listas por nota sem piso de votos podem mudar para títulos de poucos votos.

46 listas de profissionais de terceiros: identidade do autor verificada; 796 filmes na primeira página, 791 com o crédito exato da função. Os 5 restantes tinham créditos musicais relacionados (Music/consultoria/condução), não pessoas aleatórias. Assim, **as listas de autores estão em geral corretas**; não há necessidade de substituí-las por atacado. Para diretor/ator, Nuvio suporta DIRECTOR/PERSON usando créditos atuais; fotografia, música e roteiro não têm resolvedor nativo específico de função. Manter listas de terceiros verificadas quando isso for melhor; elas não têm frequência de atualização garantida.

## 3. Dinamismo de catálogo e datas

- 1.115 fontes TMDB Discover + 54 Company + 62 Collection + 18 créditos representam **1.249 fontes nativas** que consultam a metadata atual a cada resolução; há 58 listas TMDB e 11 Trakt de terceiros. Lista atual não significa que sua curadoria é atualizada em intervalo conhecido.
- 17 janelas de lançamento terminam em 24/12/2026 e 4 de próximas estreias iniciam 25/12/2026; envelhecem sem refresh. O script separado `refresh-collections-v2-windows.py` existe, mas não está automatizado para a V2 e o workflow mensal modifica somente `collections.json` legado. Três fontes de Séries consagradas têm corte 23/12/2025 (provável regra de antiguidade relativa): explicitar e renovar, se essa for a intenção.
- Próximas estreias tem apenas Ação/Aventura, Ficção/Fantasia, Séries de aventura e Anime de ação, não um calendário geral. Criar fontes amplas ou renomear para refletir o recorte. **Nuvio aplica Hide Unreleased Content também aos catálogos TMDB e Trakt**: se ativado, impede exibir próximas estreias. Precisamos verificar essa opção na conta/dispositivo.
- Anime da temporada é hoje uma janela de 120 dias (filmes 180); não é a janela trimestral estrita. TMDB usa first_air_date para séries, não distingue temporadas novas de séries antigas ou episódios. "Lançamentos disponíveis no streaming" combina data de estreia da obra e disponibilidade BR atual, não a data em que chegou no serviço. Não prometer calendário completo sem fonte verificada; demografias de anime por gêneros TMDB são aproximações, não classificação AniList.
- Não há importação por URL automática no fluxo comprovado. Renovar o JSON no GitHub não atualiza automaticamente o perfil importado; distribuir com exportação V2 estável e reimportar quando necessário. Nuvio sincroniza a configuração importada entre dispositivos do perfil sem puxar a branch GitHub.

## 4. Destaques: conteúdo dinâmico, capas desatualizadas

As oito listas públicas (IDs 8687275–8687282) estão ativas e retornaram 5–48 títulos cada. **Nenhuma das obras usadas nas oito capas atuais ainda consta de suas listas**, mesmo após examinar todas as páginas. Exemplo inequívoco: Saga em destaque mostra Bridget Jones na capa, mas atualmente lista cinco filmes de Duro de Matar. O gerador antigo escreve arquivos `-v2.webp`, enquanto a V2 referencia `-v3-type68.webp`; não há schedule de renovação habilitado. Corrigir o pipeline para renderizar a partir dos mesmos IDs e atualizar o caminho efetivamente exibido, preservando tipografia de 68 px, proveniência, cache e consistência. Não fazer deploy parcial se uma lista falhar; preferir capa neutra caso a curadoria mude e não haja fonte válida de imagem.

## 5. Ordem recomendada

1. Corrigir os IDs obsoletos/errados, temas sem filtro e abas realmente vazias usando os candidatos testados; consolidar duplicações que surgirem na correção e não perder a rastreabilidade das 1.407 origens.
2. Validar novamente as consultas alteradas e executar a auditoria geral; impedir regressões com testes de identidade de keyword, contagem mínima apropriada, assinatura efetiva após importador e filtros esperados por grupo.
3. Corrigir o dinamismo de janelas e Spotlight, com arquivo de distribuição separado e URLs públicas estáveis. Verificar Trakt no Nuvio ou com client ID de leitura autorizado (não requer credencial de usuário para listas públicas). 
4. Smoke no Nuvio em perfil isolado: conferir temas, Telecine/Discovery+, DreamWorks/Warner, Trakt, futuras estreias (config Hide Unreleased), atualização de capas/cache, paginação e navegação das 19 coleções. Só substituir o perfil ativo após validação.

### Código Nuvio consultado
[Modelo de coleção](https://github.com/NuvioMedia/NuvioTV/blob/29184842c62eedffd60082ff250f060303b7492e/app/src/main/java/com/nuvio/tv/domain/model/Collection.kt) · [Importador](https://github.com/NuvioMedia/NuvioTV/blob/29184842c62eedffd60082ff250f060303b7492e/app/src/main/java/com/nuvio/tv/data/local/CollectionsDataStore.kt) · [Resolvedor TMDB](https://github.com/NuvioMedia/NuvioTV/blob/29184842c62eedffd60082ff250f060303b7492e/app/src/main/java/com/nuvio/tv/core/tmdb/TmdbCollectionSourceResolver.kt) · [API](https://github.com/NuvioMedia/NuvioTV/blob/29184842c62eedffd60082ff250f060303b7492e/app/src/main/java/com/nuvio/tv/data/remote/api/TmdbApi.kt) · [Resolvedor Trakt](https://github.com/NuvioMedia/NuvioTV/blob/29184842c62eedffd60082ff250f060303b7492e/app/src/main/java/com/nuvio/tv/core/trakt/TraktPublicListSourceResolver.kt) · [Tela de pasta / filtragem de lançamentos](https://github.com/NuvioMedia/NuvioTV/blob/29184842c62eedffd60082ff250f060303b7492e/app/src/main/java/com/nuvio/tv/ui/screens/collection/FolderDetailViewModel.kt).
