# Proteção de conteúdo — Collections V2 (24/12/2026)

- Política para as 1.099 fontes TMDB Discover (incluindo as 62 de Animes): cinco palavras-chave verificadas do TMDB para conteúdo pornográfico, combinadas pelo operador `|`, validado por controles positivos. A API Discover também exclui a marcação adulto por padrão.
- Não excluímos indiscriminadamente classificação indicativa +18, ecchi, nudez, violência sexual, prostituição ou temas sexuais. Substituímos a lista genérica previamente existente em sete estúdios por termos específicos.
- [Controles da API](keyword-controls.json): todas as consultas de controle retornaram zero após a exclusão; não são contagens de obras únicas.
- [Auditoria inicial](live-audit-summary.json): 1.254/1.254 fontes TMDB não vazias, 10 Trakt sem credencial para avaliação, zero flags adult na primeira página das consultas Discover. Em todas as páginas das listas TMDB externas, partes de coleções e créditos relevantes: 3.976 registros, uma flag adult em Tarantino, zero campos adult ausentes.
- [Auditoria complementar](external-special-audit.json): 339 animações distintas em fontes TMDB externas verificadas por palavras-chave, zero correspondências.
- [Correção pontual](external-repair.json): troca da fonte de créditos Tarantino por portfolio público 8659082, conjunto idêntico aos 15 créditos de direção sem flag adult, zero obras adicionais ou legítimas perdidas, e zero correspondências das cinco palavras-chave. O resultado atual mantém 347 pastas, 19 coleções, 1.264 fontes e todas as capas.
- CI [filtros](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51668511733), [animações externas](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51669232062), [reparo](https://github.com/jssantogit/my-nuvio-settings/actions/runs/51669652752). A validação estática e a rolagem de janelas preservam a política.

## Limites reais
O NuvioTV 1.1.1 encaminha `withoutKeywords` apenas no resolver Discover. LIST, COLLECTION, DIRECTOR, PERSON e Trakt não oferecem filtragem individual equivalente no JSON. A auditoria é de metadados, não um controle parental universal nem garantia sobre listas externas futuras, metadados incorretos ou conteúdo de addons. A exportação precisa ser reimportada pelo usuário; a atualização diária não altera sua conta.
