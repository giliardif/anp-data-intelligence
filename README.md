# ANP Pipeline — Preços de Combustíveis

Projeto de Giliardi Freitas. Base recuperada do ZIP de 05/09/2026 e revisada em
19/12/2026. O dashboard atual é Streamlit com **dados sintéticos de exemplo**.
O frontend em **HTML/CSS/JavaScript já está implementado**, conforme o mockup aprovado.
Veja [como executar e integrar o dashboard](docs/FRONTEND.md).
Veja [a revisão técnica](docs/REVISAO.md) e [o mockup](docs/mockup-visao-geral.png).

Pipeline de dados end-to-end (extração → transformação → carga → API)
usando dados públicos da Série Histórica de Preços de Combustíveis e
de GLP da ANP.

## Arquitetura

```
CSV público (ANP)
      │
      ▼
  extract.py       → baixa o CSV bruto para data/raw/
      │
      ▼
  transform.py      → limpeza e padronização com pandas → data/processed/*.parquet
      │
      ▼
  load.py            → carrega no modelo dimensional (Postgres, via SQLAlchemy)
      │
      ▼
  api.py (FastAPI)   → expõe endpoints de consulta
      │
  pipeline.py         → orquestra tudo, com agendamento (APScheduler)
```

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

### 3. Pegar o link do CSV mais recente
A ANP não expõe uma API estável — os links dos CSVs mudam a cada
atualização semanal. Acesse:
https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis

Copie o link do arquivo mais recente e cole em `ANP_CSV_URL` no `.env`.

### 4. Rodar o pipeline manualmente
```bash
cd src
python pipeline.py
```

### 5. Rodar com agendamento automático (semanal)
```bash
python pipeline.py --schedule
```

### 6. Subir a API (a partir da raiz do projeto)
```bash
uvicorn api:app --app-dir src --reload
```
Acesse a documentação interativa em `http://localhost:8000/docs`

## Endpoints principais

| Endpoint | Descrição |
|---|---|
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

- Publicar o dashboard estático para o portfólio.
- Validar a versão conectada com o PostgreSQL do ambiente de homologação.
- Comparar esta base com a versão da VPS antes de qualquer implantação.
- Configurar implantação e agendamento de coleta; o workflow de CI incluído só executa testes.

## Verificações da interface

```bash
npm run dev
npm run check
npm test
```

Sem instalação de pacotes JavaScript. Para desenvolvimento local, npm run dev
usará o servidor HTTP padrão do Python. O frontend também pode ser servido
por qualquer hospedagem estática. Consulte docs/FRONTEND.md.
