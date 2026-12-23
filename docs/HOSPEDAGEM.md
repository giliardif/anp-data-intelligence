# Hospedagem — Vercel, Render Free e Neon Free

## Arquitetura escolhida

| Componente | Hospedagem | Configuração |
|---|---|---|
| Dashboard HTML | Vercel | `frontend/`, sem instalação ou build |
| API FastAPI | Render Free | `render.yaml`, região Oregon |
| PostgreSQL | Neon Free | Projeto separado do restante dos aplicativos |
| Coleta ANP | Executor independente | `requirements-etl.txt`; infraestrutura ainda pendente |

Frontend existente: https://anp-data-intelligence.vercel.app
Repositório: `giliardif/anp-data-intelligence`, branch de produção `main`.

Esta configuração substitui a proposta de PostgreSQL pago no Render.
O Blueprint contém somente a API free. Não define nem provisiona um banco
no Render. O projeto Neon deve pertencer a uma organização no plano Free;
não ativar upgrade, serviços pagos ou cartão para esta implantação.
As cotas gratuitas continuam limitando armazenamento, processamento e tráfego.
Conferir os limites atuais em https://neon.com/docs/introduction/plans.

## Provisionamento do Neon

1. Conectar a conta Neon e verificar a organização e seu plano Free.
2. Criar um projeto separado chamado `anp-data-intelligence`, preferindo uma
   região próxima à API em Oregon se disponível nessa conta.
3. Criar/usar um banco `anp_pipeline` e obter a URL PostgreSQL **direta** com TLS.
4. Guardar a URL apenas em variável protegida `DATABASE_URL` no executor do ETL
   e no serviço Render. Não salvar a senha no repositório ou em mensagens.
5. Executar a carga real e medir o banco com `pg_database_size(current_database())`.
   A contagem de linhas não permite prever o espaço de índices e tabelas.
6. Verificar `/health/ready`, `/pipeline/status`, `/dashboard/metadata` e os
   agregados do dashboard antes de ativar a conexão no frontend.

A conexão direta atende tanto à API inicial quanto ao ETL. O Neon também
oferece conexão com pooler, que pode ser avaliada para a API conforme o uso.
Não utilizar URLs HTTP/Data API no lugar da URL PostgreSQL.
Os parâmetros de TLS e as credenciais codificadas na URL devem ser preservados.
Referências: https://neon.com/docs/connect/connect-from-any-app e
https://neon.com/docs/connect/connection-pooling.

## Publicação e operação

O Blueprint solicita `DATABASE_URL` como segredo (`sync: false`). O bootstrap
`AUTO_CREATE_SCHEMA=true` cria tabelas ausentes no banco novo, sem apagar dados;
mudanças futuras de colunas precisam de migrações.

Após a API estar live e o banco ter dados válidos, definir `apiBase` em
`frontend/config.js` com a URL HTTPS exata retornada pelo Render. Não presumir
o hostname. CORS inclui as duas URLs estáveis da Vercel. O painel permanece
em demonstração identificada enquanto a integração não for validada.

API: `requirements-api.txt`, sem instalar Streamlit, pandas ou Parquet.
ETL: `requirements-etl.txt`, executado de forma independente. Nenhum agendamento
pago está configurado. A API free pode suspender por inatividade e o Neon pode
suspender processamento conforme o plano; o primeiro acesso pode levar mais tempo.
Não manter os serviços artificialmente ativos para esta demonstração.

`/health/live` verifica o processo; `/health/ready` verifica conexão e tabelas.
O pipeline importa somente o último mês completo publicado. Para ampliar o
histórico, medir o espaço antes e acompanhar as cotas do plano gratuito.

## Estado

A configuração para Neon está preparada no código. A criação do projeto,
a carga em PostgreSQL e a publicação dependem de acesso à conta Neon.
Este documento descreve a implantação prevista e não comprova recursos criados.
