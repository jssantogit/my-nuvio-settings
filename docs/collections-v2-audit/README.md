# Collections V2 — auditoria de sobreposições

**Decisão em análise, sem alterações na estrutura.** Fonte: exportação original de João, preservada integralmente em [config/collections-v2.json](../../config/collections-v2.json) no commit `525d194b39f3f42aae9404a741794719cf446601`. SHA-256: `53903c64e18682eb43f3b732dc5f0c8cca9bbf9ef0c88de832b40459037512f7`. 15 seções, 375 pastas, 1.407 fontes (1.390 TMDB e 17 Trakt). A configuração operacional não foi alterada; tampouco as capas ou os índices de prévia.

## Resposta à questão editorial

O problema não é um mesmo título aparecer em duas coleções. O problema é duas **entradas de navegação responderem à mesma intenção**, especialmente quando oferecem a mesma consulta ou apenas mudam a ordenação. Filmes de romance e séries de romance têm pequenas diferenças de filtro, mas o gênero é o mesmo. O destino natural é uma única pasta Romance em Climas e Temas, com fontes Filmes, Séries, Anime e Doramas, e linhas recentes/populares/melhores consolidadas.

Definir um dono não significa jogar conteúdo fora. Antes de remover uma pasta, migrar as consultas únicas que contribuam para o novo destino, corrigir o filtro e deduplicar consultas realmente iguais. Exceções deliberadas: um recorte dinâmico editorial, a linguagem local de um formato (isekai, mecha), um catálogo por origem cultural ou um formato documental — quando a intenção é diferente e os critérios provam isso.

## Evidência estática

| Comparação | Assinaturas distintas | Pares com fonte compartilhada | Pares entre seções | Pastas com o conjunto integral igual |
|---|---:|---:|---:|---:|
| Consultas normalizadas, incluindo ordenação | 1.336 | 62 | 38 | 2 pares |
| Mesma condição de seleção, ignorando ordenação | 1.316 | 65 | 40 | 2 pares |
| Núcleo de consulta, sem ordenação, notas/votos e janelas de data | 714 | 314 | 194 | 36 pares candidatos |

A primeira linha contém 60 assinaturas repetidas em mais de uma pasta (71 ocorrências excedentes). Isto não equivale a 71 pastas descartáveis. A terceira linha é **triagem**, não prova de duplicação: por exemplo, duas décadas disjuntas têm núcleo de consulta igual se removermos a data. Identidades TMDB/Trakt, formatos, redes, provedores, países, idiomas, gêneros e palavras-chave são preservados. Rótulos de exibição são ignorados quando existe ID explícito. Todas as 375 pastas estão em [folder-recommendations.csv](folder-recommendations.csv); os pares e seus denominadores estão em [query-overlap.csv](query-overlap.csv).

### Casos comprovados (prioridade 1)

| Pastas | Consultas coincidentes | Proposta |
|---|---:|---|
| Streaming e Redes / Globoplay × Cinema Brasileiro / Globoplay · Brasil | 6/6 e 6/6 | Um único Globoplay em Streaming; serviço disponível não significa produção brasileira. |
| Anime / Romance e drama em anime × Romance e slice of life | 4/4 e 4/4 | Fundir; se houver slice of life independente, criar somente com filtro próprio. |
| Ásia e Doramas / Cinema asiático × Épocas, Países e Autores / Cinema asiático | 5/6 em cada | Um único agregador na Ásia, incorporando as fontes exclusivas de Hong Kong e Indonésia. |
| Descobrir / Curadoria da comunidade × Épocas, Países e Autores / Prêmios e festivais | 4/4 e 4/7 | Prêmios é o dono. Substituir por comunidade autêntica ou fundir. |
| Anime / Animes de batalha e aventura × Ação e aventura | 2/3 e 2/4 | Uma pasta; migrar fontes de fantasia/filmes de ação ainda úteis. |
| Descobrir / Cinema fora do circuito × Filmes / Cinema independente | 2/3 e 2/5 | Filmes mantém catálogo fixo; Descobrir ganha curadoria rotativa realmente distinta. |
| Descobrir / Animação em evidência × Filmes / Cinema de animação e Séries / Séries de animação | 2/6 com cada | Animação e Família é o dono do catálogo; Descobrir guarda recorte dinâmico. |
| Filmes / Cinema independente × Épocas, Países e Autores / Grandes estúdios | 2/5 e 2/10 | Searchlight e Focus são idênticos; A24 tem mesma seleção com outra ordenação. Diferenciar índice de estúdios e curadoria. |

### Romance, a sobreposição que motivou a revisão

- **Climas e Temas:** 6 fontes — filme de gênero 10749; TV por keyword 9840; doramas KR/JP/CN e anime japonês por keyword 9840.
- **Filmes:** 4 fontes — gênero 10749, exclusão de animação/documentário, ordenações recentes, populares, melhores e clássicos.
- **Séries:** 4 fontes — gênero 18|35 e keyword 9840, mais doramas românticos; filtros/exclusões e mínimos de votos diferentes.
- **Anime:** duas pastas com as mesmas quatro consultas (romance, escola, drama, filmes de romance).
- **Ásia:** Romance asiático contém fontes coreana e chinesa de drama genérico sem keyword de romance; coincide integralmente com uma consulta de K-dramas e outra de C-dramas. Antes de migrar, corrigir o predicado, não apenas o título.

As três primeiras pastas **não** são configurações iguais; seus recortes convergem editorialmente. A consolidação deve preservar os filtros úteis, inclusive anime, doramas e os cortes temporais, sem fazer com que várias linhas mostrem praticamente a mesma seleção.

## Proposta de propriedade por grupo

### 1. Filmes e Séries — prioridade estrutural

Retirar das duas seções o papel de menu de gêneros. Nas 21 pastas de Filmes, 16 estão candidatas à consolidação; nas 16 de Séries, 12. Algumas são duplicatas internas, outras são gêneros transversais, outras pertencem a uma seção especializada.

- **Romance, comédia, fantasia, crime, guerra, suspense e mistério:** Climas e Temas é o dono. Unir as consultas análogas de filmes/séries, não apenas renomear.
- **Ação e aventura, ficção científica, drama, terror geral, história e suspense geral:** criar/fortalecer âncoras transversais que hoje faltam, pois remover pastas antes disso eliminaria cobertura. Subtemas existentes (terror folclórico, cyberpunk, investigação, guerras) não substituem automaticamente um gênero abrangente.
- **Aventura** é subconjunto conceitual de Ação e aventura; **Thriller** e **Mistério** se cruzam com Suspense e mistério. Nas séries, Mistério e suspense e Séries de mistério têm o mesmo gênero-base 9648, com limites/ordenação diferentes.
- **Romance e comédia:** conservar como subrecorte interseccional dentro de Romance/Comédia, e não como outra entrada genérica em Filmes.
- **Cinema de animação, Séries de animação, Cinema familiar e Séries familiares:** integrar a Animação e Família (com fontes por formato).
- **Filmes:** conservar Cinema independente, Faroeste e Música e musicais enquanto forem recortes de tradição/linguagem próprios; avaliar História e biografias e Esportes para migração temática posterior. Novas entradas de formato/linguagem podem ser concebidas, mas ainda não aprovadas.
- **Séries:** conservar Séries atuais, Séries consagradas, Minisséries e telefilmes premiados e Novelas. As duas primeiras precisam critérios claros de atualidade e reconhecimento: popularidade/mais votadas não asseguram atualidade e o corte de 2020 não é dinâmico. Recortes estruturais adicionais (antologias, séries limitadas, sitcoms) só com filtros verificados.

### 2. Climas e Temas — dono dos gêneros e atmosferas

As 65 pastas são o centro da navegação por assunto e sensação, incluindo as subcategorias. Não fundir subtemas só por terem o mesmo gênero amplo: romance escolar vs romance, investigação vs whodunit, terror sobrenatural vs slasher/body horror, fantasia vs mitologia, por exemplo. Validar que palavras-chave e restrições tornam essas diferenças reais; preservar os formatos e a abrangência das fontes. A migração dos gêneros gerais precisa de critérios de inclusão/exclusão consistentes entre TV e filmes.

### 3. Anime, Ásia e Doramas, Animação e Família, Desenhos e Nostalgia

- **Anime:** preservar vocabulário e recortes próprios (isekai, mecha, artes marciais, competições, vida cotidiana, estúdios, filmes), não rótulos como shoujo/seinen se só consultam gêneros genéricos. Fundir a duplicata de romance e os dois catálogos de ação/batalha. Animes recentes e Anime · lançamentos em evidência: o segundo só ordena ação/fantasia/drama por data, não demonstra lançamentos futuros; incorporar linhas ou definir lançamento real.
- **Ásia:** identidade por país/formato. Preservar K/J/C-dramas, demais origens e cinema nacional. Consolidar Cinema asiático global em um único lugar. Romance asiático é problema de filtro, não só de estrutura. Suspense/crime e fantasia regionais podem virar fontes regionais de Climas e Temas; preservar somente se houver intenção cultural claramente distinta. Doramas históricos hoje admite drama genérico (18|10768), portanto requer filtro histórico.
- **Animação e Família:** dono do meio e do público familiar. Disney e Walt Disney Studios sobrepõem companhia 6125, mas não são consultas idênticas; unificar, conservando filmes/séries e distinguindo live-action familiar. Pixar, DreamWorks, Ghibli etc. são estúdios próprios. Grandes animações e Animações recentes são legítimas se qualificação e janela forem distintas.
- **Desenhos e Nostalgia:** focar acervo televisivo clássico/temporal, não toda a produção dos estúdios. Nickelodeon e Nickelodeon · acervo clássico sobrepõem rede 13 e janela histórica; unir e exigir animação. Disney clássico/TV, Warner/Looney Tunes e DreamWorks TV podem coexistir com estúdios gerais se forem só televisão ou acervo nostálgico; evitar marcas sem recorte histórico. Décadas de desenhos são recortes distintos das eras do cinema inteiro.

### 4. Programas de TV, Documentários, Streaming e Redes

- **Programas de TV:** formatos não ficcionais (realities, game shows, talk shows, culinária, reformas, talentos). Rede é fonte, não tema: A&E, MTV, Bravo e outras marcas devem ser avaliadas como entradas de Redes; Culinária/Food Network, Travel Channel/Viagens, MotorTrend/Carros, Cooking Channel/Culinária e Game Show Network/Game shows são sobreposições marca/tema. Unir imóveis e estilo de vida a casas/reformas e estilo de vida. Talentos e conhecimentos requer distinção de competição/quiz.
- **Documentários:** continuar separado, pois tema igual em ficção não implica a mesma experiência. Investigações de TV vs Crime real: separar factual/documental de reality. Biografias e histórias reais vs Biografias usam palavras-chave distintas (9672 e 5565), mas devem compartilhar um destino editorial, preservando ambos os recortes. Escândalos e investigações pode ser próprio se focar escândalos políticos/financeiros. Natureza/oceanos, ciência/astronomia, história/antiguidade, guerra/Segunda Guerra são agregados e subtemas distintos.
- **Streaming e Redes:** dono de disponibilidade e emissora. Globoplay duplicado é comprovado; HBO rede (network 49) não é o mesmo que disponibilidade Max (provedores BR), explicitar a diferença no rótulo. Descobrir pode manter uma visão transversal de novidades, mas data de estreia não demonstra a data de entrada no serviço.

### 5. Franquias e Universos, Cinema Brasileiro, Épocas, Países e Autores

- **Franquias e Universos:** 51 pastas com intenção de IP/saga. Preservar; coincidir com gênero não torna uma franquia redundante. Rocky/Creed podem ser agrupados editorialmente, mas não há prova de fontes idênticas. Destaques/Saga em destaque é rotativa, não substitui o catálogo permanente.
- **Cinema Brasileiro:** região é intenção própria, diferente de gêneros gerais. Manter Brasil como recorte dedicado, distinguindo catálogo nacional de disponibilidade Globoplay. Clássicos até 1989, cinema 1990–2009 e contemporâneo desde 2010 são janelas disjuntas; renomear Cinema de outros tempos para explicitar. Animação brasileira x desenhos brasileiros: separar catálogo nacional de acervo televisivo clássico. Programas brasileiros pertence ao Brasil, com acesso temático geral em Programas de TV.
- **Épocas, Países e Autores:** época, origem e autoria são eixos próprios. Décadas separadas não são duplicatas apesar de terem mesmo núcleo sem data; a pasta de clássicos antes de 1980 é um agregador a avaliar. Cinema latino-americano/europeu vs países individuais são hierarquia útil se incluírem países sem entrada. Cinema asiático deve ter dono único na Ásia. Diretores essenciais, mestres, contemporâneos; atores atuais e grandes nomes têm listas distintas. Grandes estúdios, prêmios e festivais são índices estáveis; Destaques e Descobrir devem curar, não repetir essas listas.

### 6. Destaques e Descobrir — duas funções, não outras categorias

Destaques: oito listas editoriais, com função de vitrine; preservar. Descobrir: rota transversal de descoberta (em alta, novidades, qualidade, comunidades, cult, redescoberta), não uma cópia dos índices estáveis. Redescobertos e Clássicos para redescobrir têm janelas sobrepostas; uma pasta curada dá conta. Grandes produções em evidência usa gênero + popularidade, sem evidência de grandes produções ou expectativas; reformular. Curadoria da comunidade contém somente prêmios; corrigir. Cinema fora do circuito e Animação em evidência são válidos apenas como descoberta dinâmica diferente do catálogo.

## Plano proposto, não aplicado

A lista por pasta marca **39 candidatas à consolidação**, **22 para reformular**, **3 para mover**, **39 para validar** e **272 a preservar** (235 sem intervenção prioritária + 37 explicitamente distintas). Não é uma contagem de exclusões definitivas; algumas novas âncoras são necessárias e as fontes únicas devem migrar antes de qualquer remoção.

| Seção | Total | Consolidar | Reformular | Mover | Validar | Preservar |
|---|---:|---:|---:|---:|---:|---:|
| Destaques | 8 | 0 | 0 | 0 | 0 | 8 |
| Descobrir | 14 | 1 | 5 | 0 | 2 | 6 |
| Climas e Temas | 65 | 0 | 0 | 0 | 0 | 65 |
| Filmes | 21 | 16 | 0 | 0 | 2 | 3 |
| Séries | 16 | 12 | 2 | 0 | 0 | 2 |
| Anime | 23 | 3 | 2 | 0 | 6 | 12 |
| Ásia e Doramas | 19 | 1 | 2 | 0 | 2 | 14 |
| Desenhos e Nostalgia | 18 | 1 | 1 | 0 | 8 | 8 |
| Animação e Família | 16 | 1 | 3 | 0 | 3 | 9 |
| Programas de TV | 30 | 1 | 5 | 3 | 12 | 9 |
| Documentários | 17 | 1 | 0 | 0 | 1 | 15 |
| Streaming e Redes | 27 | 0 | 1 | 0 | 0 | 26 |
| Franquias e Universos | 51 | 0 | 0 | 0 | 0 | 51 |
| Cinema Brasileiro | 13 | 1 | 1 | 0 | 1 | 10 |
| Épocas, Países e Autores | 37 | 1 | 0 | 0 | 2 | 34 |
| **Total** | **375** | **39** | **22** | **3** | **39** | **272** |

Ordem recomendada: (1) resolver as duplicatas comprovadas; (2) migrar gêneros de Filmes/Séries para Climas e Temas e garantir a cobertura; (3) distinguir anime/Ásia/animação e catálogos de origem; (4) alinhar TV, docs, redes e recortes editoriais; (5) validar consultas e revisar a lista final de capas antes da produção restante. As 166 imagens existentes podem ser reaproveitadas/arquivadas, não precisam ser apagadas.

## Validação e limites

Análise de configuração, não de resultados em tempo real. Nem a igualdade de núcleo nem o mesmo gênero prova que os primeiros N títulos do catálogo serão iguais. Antes de efetivar fusões, conferimos filtros/operadores e parâmetros suportados pelo app, comparamos amostras de resultados e preservamos as fontes exclusivas. Também testar o significado real das palavras-chave e a origem dos catálogos. Para reproduzir o cruzamento estático:

```sh
python scripts/audit-collections-v2.py config/collections-v2.json docs/collections-v2-audit
```

Arquivos: [métricas](metrics.json), [inventário das 375 pastas](folder-inventory.csv), [pares com consultas compartilhadas](query-overlap.csv), [recomendações por pasta](folder-recommendations.csv).
