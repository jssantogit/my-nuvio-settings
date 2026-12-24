# Collections V2 — estrutura consolidada

Aprovado por João em 24/12/2026: resolver redundâncias **em todas as 15 seções** antes da próxima produção de capas. O arquivo de trabalho é [config/collections-v2.json](../../config/collections-v2.json); o [original imutável](../../config/collections-v2-original.json) possui os mesmos bytes do upload e continua no histórico. A configuração operacional da main não foi alterada.

## Resultado

- **375 → 325 pastas** (63 entradas consolidadas, 13 criadas para preservar cobertura e separar marcas/temas, 15 movidas entre seções).
- **1.407 → 1.315 consultas**, com **zero consultas normalizadas idênticas** entre pastas. As 1.407 origens estão rastreadas no ledger; não se afirma que todos os antigos filtros ficaram literalmente inalterados: filtros enganosos foram corrigidos, uniões foram divididas e mínimos de votos redundantes foram unificados.
- Todas as 39 candidatas originais à consolidação foram resolvidas. As demais sinalizadas tiveram decisão documentada: reformulação, mudança de seção, fusão adicional ou permanência por recorte realmente diferente.
- 117 capas aprovadas continuam em uso, 68 capas antigas permanecem provisoriamente e 140 pastas não têm capa atual. Assim, **208 capas ainda precisam de produção/revisão**. As 49 imagens aprovadas que não aparecem na estrutura atual continuam intactas no repositório; nenhuma capa foi apagada. URLs novas e hideTitle estão sincronizados no arquivo de trabalho.

| Seção | Antes | Depois | Capas aprovadas | A produzir/revisar |
|---|---:|---:|---:|---:|
| Destaques | 8 | 8 | 8 | 0 |
| Descobrir | 14 | 9 | 7 | 2 |
| Climas e Temas | 65 | 73 | 65 | 8 |
| Filmes | 21 | 3 | 3 | 0 |
| Séries | 16 | 4 | 4 | 0 |
| Anime | 23 | 15 | 15 | 0 |
| Ásia e Doramas | 19 | 15 | 15 | 0 |
| Desenhos e Nostalgia | 18 | 13 | 0 | 13 |
| Animação e Família | 16 | 15 | 0 | 15 |
| Programas de TV | 30 | 12 | 0 | 12 |
| Documentários | 17 | 16 | 0 | 16 |
| Streaming e Redes | 27 | 44 | 0 | 44 |
| Franquias e Universos | 51 | 51 | 0 | 51 |
| Cinema Brasileiro | 13 | 12 | 0 | 12 |
| Épocas, Países e Autores | 37 | 35 | 0 | 35 |
| **Total** | **375** | **325** | **117** | **208** |

## Regras aplicadas

- Climas e Temas é dono da navegação temática de ficção. Romance, comédia, fantasia, crime, suspense, mistério, ação, drama e demais gêneros agora reúnem filmes, séries e recortes específicos; oito âncoras novas preservam cobertura geral sem apagar subtemas. Documentários/notícias/reality/talk têm donos próprios. TV 10765 é ficção científica/fantasia combinada; o novo recorte sci-fi TV usa palavras-chave já existentes. 
- Filmes fica com Faroeste, Música e musicais, Cinema independente; Séries fica com atuais, consagradas, minisséries/telefilmes premiados e novelas. São recortes próprios, e a navegação de gênero está em Climas.
- Anime mantém 15 pastas, com recortes próprios de anime/estúdios/origem cultural. Romance genérico, ação, drama, mistério e terror migram para as respectivas âncoras; isekai e artes marciais têm dono próprio, vida escolar e amadurecimento continuam por critérios específicos do anime. Não há duas pastas de romance no Anime.
- Ásia preserva a origem cultural, não outra lista genérica de romance/crime/fantasia. A falsa seleção de romance asiático (drama genérico) retorna às pastas nacionais; o filtro de romance efetivo vai para Climas. Doramas históricos genéricos foram separados em drama/TV guerra e política/história cinematográfica. Cinema asiático existe uma vez, inclui Hong Kong e Indonésia.
- Descobrir é transversal: prêmios saem da falsa comunidade; cinema independente fixo fica em Filmes, cinema mundial aclamado continua em Descobrir. Lançamentos disponíveis no streaming é uma consulta agregada e datada, não uma cópia de sete catálogos nem uma alegação de data de entrada na plataforma. Próximas estreias emprega janela futura; séries atuais, anime recente e animação recente empregam janelas explícitas. A rotina [refresh-collections-v2-windows.py](../../scripts/refresh-collections-v2-windows.py) atualiza essas datas com alvo explícito, sem modificar a configuração operacional.
- Desenhos e Nostalgia guarda acervos de personagens/estúdios históricos e épocas de televisão; Nickelodeon foi unificado, animação brasileira possui dono Brasil, Adult Swim/Disney Junior/PBS vão para Animação e Família. Os filtros de marcas clássicas de desenhos foram delimitados à animação.
- Animação e Família reúne filmes/séries animadas, família, estúdios, públicos e recortes internos. Disney fundido, Walt Disney Pictures live-action fica no índice de estúdios. Aventura, comédia e fantasia familiares viram fontes na pasta Para toda a família.
- Redes/canais têm dono único em Streaming e Redes, com 15 movimentos no total entre seções; Discovery Channel e Discovery+ não são a mesma entidade. Programas retém 12 formatos/temas. Investigation Discovery vira rede, consultas documentais de crime vão para Documentários. Globoplay é único, e Max é separado da rede HBO. Biografias e histórias reais documentais foram unificadas sem apagar as duas palavras-chave; documentário esportivo e civilizações antigas são experiências distintas da ficção de mesmo tema.
- Franquias e Universos permanece com 51 IPs; Cinema Brasileiro preserva gêneros nacionais e faixas de tempo disjuntas. Épocas e autores mantém décadas disjuntas, listas de artistas distintas e índices regionais úteis, retirando duplicação de Ásia, agregador de clássicos e fontes de estúdios já pertencentes a outras seções.

## Evidência e reprodução

[Resolução individual das 375 pastas](folder-resolution.csv), [eventos de migração](migration-events.json), [ledger das 1.407 fontes originais](source-ledger.json), [resumo por seção](summary.json) e [status das capas](../../config/collections-v2-cover-status.json).

```sh
python scripts/consolidate-collections-v2.py config/collections-v2-original.json config/cover-typography-manifest.json /tmp/consolidated --as-of 2026-12-24
python tests/validate-collections-v2.py
```

A auditoria é de consulta e estrutura, não uma execução ao vivo da TMDB/Trakt nem importação física no Nuvio. O teste verifica identidade dos originais, rastreabilidade das consultas, ausência de duplicatas normalizadas, forma do JSON, critérios incompatíveis de gênero/data, todos os 39 alvos e correspondência de capas. Uma mesma obra pode legitimamente aparecer em duas intenções distintas (por exemplo anime por estúdio e por gênero, ou uma franquia e um filme em uma plataforma). Critério: eliminar duplicatas de entradas/consultas, não proibir uma obra de aparecer em facetas legítimas diferentes.
