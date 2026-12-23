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
o hostname. CORS inclui as duas URLs estáveis da Vercel. A configuração publicada aponta para `https://anp-api.onrender.com`.
A demonstração local pode ser ativada configurando `apiBase` como string vazia.

O build instala `requirements-api.txt` e `requirements-etl.txt` e executa
`scripts/bootstrap_database.py`: cria tabelas ausentes e importa dados apenas
se não houver observações. Uma base preenchida é preservada. A primeira carga
é uma etapa de build, antes de ativar a API; falhas impedem o deploy.
O processo HTTP inicia somente o FastAPI. Coletas posteriores são independentes. Nenhum agendamento
pago está configurado. A API free pode suspender por inatividade e o Neon pode
suspender processamento conforme o plano; o primeiro acesso pode levar mais tempo.
Não manter os serviços artificialmente ativos para esta demonstração.

`/health/live` verifica o processo; `/health/ready` verifica conexão e tabelas.
O pipeline importa somente o último mês completo publicado. Para ampliar o
histórico, medir o espaço antes e acompanhar as cotas do plano gratuito.

## Estado

Projeto Neon criado: `dry-hall-14624669`, organização Giliardi no plano Free,
região AWS Oregon, PostgreSQL 16, banco `anp_pipeline`, branch `production`.
Serviço Render Free: `srv-dclhtnrtqb8s73dkeu2g`, URL https://anp-api.onrender.com.
A API atualmente acompanha a branch `feat/backend-real-data`; o frontend da
Vercel acompanha `main`. O Blueprint declara `main` para futuras implantações.
Mudanças posteriores do backend precisam ser publicadas na branch do serviço
ou ter sua configuração de branch atualizada no Render.

Validação em 22/12/2026: deploy `dep-dclhtobtqb8s73dkev5g` live; primeira
carga completed com 90.998 observações, 9.376 revendas, datas de 02 a 30/11/2026,
tamanho total do banco de aproximadamente 22 MB. Endpoints de saúde, status,
metadados e dashboard responderam 200; filtro de Pernambuco e CORS da Vercel
foram verificados. O dashboard conectado também está em https://anp-api.onrender.com/app/.

As credenciais ficam em variáveis privadas, com autorização explícita para a
conexão Neon–Render. Não estão disponíveis no frontend ou no repositório.
Coletas periódicas e acionamento pelo painel ainda não estão configurados.
