# Hospedagem gerenciada — Vercel e Render

Frontend: Vercel, repositório giliardif/anp-data-intelligence, branch main,
saída frontend definida no vercel.json, sem instalação e sem build.
URL principal: https://anp-data-intelligence.vercel.app

Backend: FastAPI no Render, região Oregon, definido por render.yaml.
PostgreSQL: instância dedicada no mesmo workspace/região, acessível apenas
pela rede privada. Não depende da VPS nem altera bancos dos outros projetos.

## Plano preparado para revisão

- API no plano free, sujeita a suspensão por inatividade e cotas do workspace.
- PostgreSQL 0.1c-256mb, 1 GB, autoscaling de armazenamento desativado.
- Referência consultada em 19/12/2026: compute US$ 6/mês e armazenamento
  US$ 0,30/GB/mês. Estimativa base: US$ 6,30/mês, sem conversão cambial,
  impostos, tráfego excedente ou alterações de plano.
- O único Postgres free permitido no workspace já pertence a outro projeto.
- O planejamento do Blueprint não provisiona recursos. Aplicação aguarda
  autorização do plano revisado.

## Integração

Após o backend estar live e o banco ter dados válidos, definir apiBase no
frontend/config.js para a URL HTTPS exata retornada pelo Render. Não usar
um hostname presumido: o Blueprint pode acrescentar um sufixo ao nome.
CORS já está preparado para as duas URLs estáveis da Vercel.
O site permanece em demonstração identificada até concluir a integração.

O processo da API usa requirements-api.txt, sem instalar Streamlit, pandas
ou Parquet. O ETL usa requirements-etl.txt separadamente. Não foi configurada
coleta periódica nesta etapa; não executar agendamento em uma API free,
pois ela pode suspender por inatividade. A escolha de execução da coleta
será definida ao preparar a alimentação real do banco.

O bootstrap AUTO_CREATE_SCHEMA=true cria tabelas ausentes no banco novo,
sem apagar dados; mudanças de schema posteriores precisam de migrações.
/health/live verifica o processo; /health/ready verifica a conexão com o banco.
Nenhum segredo é registrado no repositório.
