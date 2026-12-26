# Coleções Nuvio

[**Baixar collections.json**](https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/main/collections.json) · [Prévias das 19 coleções](docs/tv-backdrops/preview.jpg) · [Fundos por pasta](docs/folder-backdrops/) · [Novidades observadas no Brasil](docs/streaming/)

A configuração publicada reúne 19 coleções, 347 pastas e 1.267 fontes. O arquivo da raiz é a única configuração importável.

## Importar ou migrar

1. Exporte um backup das suas coleções atuais no [gerenciador do Nuvio](https://nuvio.tv/account?tab=collections).
2. Baixe o JSON pelo link acima. Em **Import**, selecione o arquivo e use **Replace** para substituir o conjunto anterior. Essa opção substitui também personalizações locais. **Add** pode criar duplicatas.
3. Atualize o aplicativo. Se você tinha uma versão com imagens em outra branch, reimporte esta versão para receber os endereços da main.

O GitHub não sincroniza a conta. Reimporte para receber alterações de filtros, datas e estrutura. Imagens com endereço fixo podem mudar sem nova importação quando o cache expirar. A troca de fundo por foco depende do layout do Nuvio TV.

## Encontrar novidades

- **Anime → Próximas estreias** exibe séries e filmes japoneses de animação, de amanhã até 365 dias à frente. A data de uma série corresponde à primeira exibição, não a novas temporadas.
- **Filmes e Séries → No streaming** tem uma aba de estreias originais recentes (180 dias para filmes, 120 para séries) e outra de todas as épocas, ordenada por popularidade. Ambas usam os provedores configurados no Brasil. A disponibilidade pode incluir modalidades diferentes da assinatura.
- O [relatório brasileiro](docs/streaming/) compara ofertas de assinatura via TMDB/JustWatch de uma amostra de obras populares e muito votadas. Mostra mudanças entre observações nos últimos 30 dias. A primeira leitura estabelece a referência. Não é uma lista completa de estreias dos serviços e não é uma aba automática do aplicativo.
- As consultas Discover usam exclusões de palavras-chave. Listas externas e resultados de terceiros não equivalem a um controle parental.

## Manutenção

O [fluxo de publicação](.github/workflows/collections.yml) executa verificações a cada push na main. A atualização diária está agendada para 10h37 UTC (7h37 de Brasília) e também pode ser executada manualmente. Requer o segredo TMDB_API_KEY e permissão de escrita do GitHub Actions. Só publica após validação.

- [Regras de datas](scripts/windows.json) e [atualização](scripts/refresh.py)
- [Seleção editorial](docs/spotlight-live/preview.jpg) e [origens](docs/spotlight-live/artwork.json)
- [Fundos das categorias](docs/tv-backdrops/manifest.json) e [origens dos fundos por pasta](docs/folder-backdrops/manifest.json)
- [Validação local](scripts/validate.py) com Python 3.12 e Pillow, a partir da raiz, via `python scripts/validate.py`

Os dados e as artes vêm do TMDB e de catálogos Trakt. A disponibilidade de streaming é fornecida por JustWatch via TMDB. Este projeto usa a API do TMDB e não é endossado nem certificado pelo TMDB.
