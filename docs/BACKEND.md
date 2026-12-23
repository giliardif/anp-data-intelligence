# Backend e coleta real

## Execução

A API e o ETL são processos independentes. A API usa `requirements-api.txt`;
a coleta usa `requirements-etl.txt` e executa `python src/pipeline.py`.
`--dry-run` baixa e valida sem abrir conexão com o banco. Ambos os comandos
carregam `.env` e respeitam variáveis já definidas no ambiente.

Sem `ANP_CSV_URL`, o pipeline lê a página oficial da ANP e seleciona o mês
mais recente com os três grupos: gasolina/etanol, diesel/GNV e GLP.
Só usa links CSV efetivamente publicados. Um mês parcialmente publicado
não substitui o último mês completo. A carga inicial cobre apenas esse mês,
não todo o histórico; os meses seguintes vão acrescentando observações.

Os arquivos mensais podem ter atraso em relação à pesquisa semanal. A API
`/dashboard/metadata` informa as datas efetivamente presentes no banco.
Configurar `ANP_CSV_URL` substitui a descoberta por um único CSV específico;
nesse modo não há garantia de cobertura dos três grupos.

## Integridade e consumo

- Download por streaming, timeout e teto de 512 MiB por arquivo.
- O arquivo de destino só fica disponível após o download completo.
- Processamento de 10.000 linhas por lote; CNPJ preserva zeros iniciais e
  tem pontuação removida; UTF-8 com BOM e Latin-1 são aceitos.
- Inserts em lote, com restrições únicas no banco evitando duplicatas.
  Reimportar ignora observações já existentes; não corrige preços antigos.
- Uma transação para todos os grupos: falha em qualquer arquivo desfaz toda
  a carga da execução, preservando dados previamente confirmados.
- PostgreSQL usa advisory lock transacional para impedir duas cargas
  simultâneas deste pipeline no mesmo banco. SQLite serve apenas à validação
  local e não implementa essa trava distribuída.
- CSVs temporários são removidos depois do processamento, inclusive em erro.

## Histórico e consultas

`pipeline_runs` registra início, término, situação, arquivos, linhas lidas,
linhas válidas e observações inseridas. Linhas válidas são contadas depois da
limpeza/deduplicação dentro de cada lote; esse número pode ser maior que o
número de observações únicas inseridas. Falhas registram apenas a classe da
exceção; detalhes de conexão e URLs não são publicados pelo endpoint.

`GET /pipeline/status` retorna `never_run`, `running`, `completed` ou `failed`,
com `last_success` da última execução concluída. Sucesso e contagens são
confirmados na mesma transação dos dados. Se o processo for terminado de
forma abrupta, o PostgreSQL desfaz a transação e libera a trava, mas o
histórico pode permanecer `running`; a próxima carga gera uma nova execução.
O status não é uma fila nem um mecanismo de recuperação de jobs.

`GET /health/ready` verifica conexão e presença de `fato_preco` e
`pipeline_runs`. Um banco acessível com tabelas ausentes responde 503.
O bootstrap `AUTO_CREATE_SCHEMA=true` cria tabelas ausentes em banco novo;
alterações futuras de colunas exigem migração.

Não existe endpoint público para disparar a carga. A execução administrativa
pelo painel e a configuração de um executor independente ficam para a
integração com a infraestrutura (Neon Free para o PostgreSQL, API no Render Free). Não executar tarefas longas em background
dentro de uma requisição da API free.

## Validação desta etapa

- Testes automatizados: descoberta do mês completo, CSV com BOM, interrupção
  de download, reimportação, rollback do conjunto e endpoints existentes.
- Consulta real à ANP em 22/12/2026: três CSVs do mês 11/2026, com 90.998
  linhas lidas e válidas no modo de validação sem banco.
- Carga integral em SQLite de validação: 90.998 observações inseridas e
  consulta HTTP do dashboard com retorno 200, incluindo filtro de Pernambuco.
- Homologação no Neon Free concluída: 90.998 observações, 9.376 revendas,
  banco com aproximadamente 22 MB e consulta do dashboard respondendo 200.
- Nenhum banco, serviço ou agendamento pago é criado por esses comandos.
