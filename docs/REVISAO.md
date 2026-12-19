# Revisão da base recuperada — 19/12/2026

Origem: arquivo anp-pipeline.zip enviado em 05/09/2026. Esta base não inclui
as mudanças feitas posteriormente na VPS; não deve sobrescrever a instalação
existente sem comparar os arquivos.

## Ajustes nesta revisão

- Carregamento centralizado do .env antes da leitura das variáveis do banco e da coleta.
- A execução manual informa erro quando ANP_CSV_URL não foi configurada.
- API valida limites, paginação e intervalo de datas; ordena resultados de forma estável.
- Tratamento valida campos obrigatórios, preços positivos e finitos, UFs válidas e textos vazios.
- CNPJ lido como texto para preservar zeros iniciais; números com vírgula decimal são aceitos.
- Geração de dados sintéticos usa caminho relativo ao projeto.
- Docker publica o banco somente na interface local; .gitignore exclui configurações privadas e dados operacionais.
- Testes de tratamento e API usam dados locais e SQLite em memória.

## Limitações e trabalho posterior

- O Streamlit existente permanece como referência: mistura produtos/unidades no KPI geral,
  lê dados sintéticos e a comparação divide o período em duas metades. No novo HTML,
  cada indicador deverá manter produto e unidade explícitos; comparação semanal exige
  períodos equivalentes e aviso quando não houver histórico suficiente.
- A API agora possui indicadores agregados e séries temporais em /dashboard.
  Monitoramento de execuções do pipeline ainda não foi implementado.
- Carga usa consultas por linha. Avaliar carga em lote, transações e concorrência antes de ampliar o volume.
- Migrações de banco e infraestrutura publicada não fazem parte desta revisão.
- Mockup aprovado e interface HTML implementada; ver docs/FRONTEND.md.
- Nenhum serviço de produção foi alterado.

## Verificação realizada

20 testes passaram: normalização e rejeição de registros inválidos, preservação
de CNPJ, configuração do driver, validação de paginação e datas, filtros,
ordenação e agregação por estado. API exercitada com SQLite em memória.
PostgreSQL real, coleta na ANP, implantação e CI remoto ainda não foram executados.

Etapa HTML: 24 testes Python e 6 testes JavaScript passaram. Incluem agregação
sobre a seleção completa, comparação por período, paginação, unidade e CSV.
