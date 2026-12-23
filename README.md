# ANP Pipeline — Preços de Combustíveis

Projeto de Giliardi Freitas. Dashboard HTML/CSS/JavaScript no estilo Power BI,
com demonstração identificada e integração com FastAPI/PostgreSQL.
Veja [o frontend](docs/FRONTEND.md), [o backend e a coleta real](docs/BACKEND.md)
e [o plano de hospedagem](docs/HOSPEDAGEM.md).

## Arquitetura

O pipeline identifica na página oficial da ANP o mês mais recente com arquivos
publicados para gasolina/etanol, diesel/GNV e GLP. Baixa os CSVs por streaming,
limpa em lotes e grava o modelo dimensional em uma transação. A API entrega
os indicadores ao dashboard e expõe o histórico da última carga.

A descoberta usa os arquivos **mensais publicados**, que podem estar defasados
em relação à pesquisa semanal. Não presume que o mês corrente já está disponível.

## Modelo de dados (star schema)

- **fato_preco**: uma linha por coleta de preço
- **dim_tempo**, **dim_localidade**, **dim_produto**, **dim_revenda**

## Como rodar

Use Python 3.12. Execute os comandos na raiz do projeto, exceto quando indicado.
O Docker Compose incluído é uma configuração **local de desenvolvimento**.

### 1. Subir o banco
```bash
docker compose up -d
```

### 2. Instalar dependências
```bash
pip install -r requirements.txt
cp .env.example .env
```

### 3. Configurar a fonte

Deixe `ANP_CSV_URL` vazio para descoberta automática dos três grupos na
[página oficial](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis).
Para importar somente um arquivo específico, configure essa variável com a URL do CSV.

### 4. Validar e executar

```bash
python src/pipeline.py --dry-run  # baixa e valida, sem conectar ao banco
python src/pipeline.py            # importa os três arquivos em uma transação
```

### 5. Agendamento local opcional

```bash
python src/pipeline.py --schedule
```

Mantém o processo ativo e executa segundas às 08h em America/Recife.
Não instalar esse agendamento dentro da API free do Render; use execução
independente. Nenhum recurso de agendamento pago foi provisionado.

### 6. Subir a API (a partir da raiz do projeto)
```bash
uvicorn api:app --app-dir src --reload
```
Acesse a documentação interativa em `http://localhost:8000/docs`

## Endpoints principais

| Endpoint | Descrição |
|---|---|
| `GET /pipeline/status` | Última execução, contagens e última carga concluída |
| `GET /health/ready` | Valida a conexão e as tabelas essenciais |
| `GET /produtos` | Lista produtos disponíveis |
| `GET /precos?estado=PE&produto=Gasolina` | Lista preços com filtros |
| `GET /precos?limit=100&offset=100` | Paginação com ordenação por data decrescente |
| `GET /precos/media-por-estado` | Preço médio agregado por estado |

## Dashboard existente e testes

```bash
streamlit run streamlit_app.py
pip install -r requirements-dev.txt
python -m pytest -q
```

O arquivo `.env` é carregado automaticamente, preservando variáveis que já
estejam definidas no ambiente. Nunca envie o `.env` para o GitHub.
Os testes usam dados locais e SQLite em memória, sem acessar o banco da VPS.

A demonstração HTML usa dados sintéticos identificados na interface. Para consultar
o banco real, execute a API e acesse `/app/`: a integração usa os endpoints agregados
`/dashboard` e `/dashboard/metadata`.

## Próximos passos

- Criar o PostgreSQL no Neon Free e validar a carga nesse ambiente.
- Publicar a API e configurar sua URL exata no frontend da Vercel.
- Definir a execução independente do ETL e o acionamento administrativo pelo painel.
  O backend desta etapa expõe consulta de status; ainda não possui endpoint de execução.

## Verificações da interface

```bash
npm run dev
npm run check
npm test
```

Sem instalação de pacotes JavaScript. Para desenvolvimento local, npm run dev
usará o servidor HTTP padrão do Python. O frontend também pode ser servido
por qualquer hospedagem estática. Consulte docs/FRONTEND.md.
