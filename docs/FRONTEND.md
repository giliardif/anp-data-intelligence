# Frontend HTML — primeira versão implementada

O mockup foi aprovado em 19/12/2026. A implementação usa HTML, CSS e JavaScript
sem framework, fontes externas ou bibliotecas de gráficos. SVG apresenta
séries e mapa; os polígonos vêm do GeoJSON que já acompanhava o projeto.

## Dois modos

| Acesso | Fonte | Configuração |
| --- | --- | --- |
| Servidor estático (`npm run dev` ou Vercel) | 5.184 observações sintéticas, 4 produtos e 27 UFs | `frontend/config.js` com `apiBase: ''` |
| FastAPI em `/app/` | Banco configurado em DATABASE_URL | `uvicorn api:app --app-dir src`; configuração da API é servida automaticamente pela rota `/app/config.js` |

O modo estático não depende de Python de análise, PostgreSQL ou VPS.
Não abra o index com file://: o navegador precisa de HTTP para buscar os JSONs.
Falhas da API são informadas; não há substituição silenciosa por dados fictícios.
A API deve ser publicada com as proteções e a infraestrutura adequadas ao ambiente.

## Recursos

- Visão geral, análise regional, histórico, dados detalhados e arquitetura interativa.
- Filtros por produto/unidade, região, estado e datas.
- Preços médio/mínimo/máximo, postos distintos e comparação de períodos de igual duração.
- Semanas nas bordas podem ser parciais; o gráfico informa essa condição.
- Média nacional do mesmo produto/unidade e datas, independente do filtro geográfico.
- Tabela com 20 registros por página. A exportação CSV contém **somente a página atual**.
- Mapa selecionável pelo teclado ou toque; estados sem dados têm cor neutra.
- Estado vazio, erro de consulta, paginação, escape de texto e neutralização de fórmulas no CSV.
- Layout responsivo com navegação horizontal e cartões em duas colunas no celular.

## API

`GET /dashboard/metadata` fornece produtos/unidades, localidades e intervalo disponível.
`GET /dashboard` exige produto e datas; aceita unidade, região, estado, page e page_size.
Indicadores agregam toda a seleção no banco, e não apenas a página da tabela.
A API recusa a combinação de diferentes unidades no mesmo indicador.

Nenhum acesso à VPS nem coleta real foi realizado nesta etapa.

## Rodar e validar

```bash
npm run dev
npm run check
npm test
python -m pytest -q
```

O servidor de demonstração usa Python padrão e porta 3000, configurável por PORT.
`npm` é opcional para servir a demonstração: `python scripts/serve_frontend.py` é equivalente.
O gerador `python scripts/prepare_frontend.py` recria os dois JSONs da demonstração.

## Publicação estática

O vercel.json define frontend como diretório de saída e dispensa build/instalação.
Esse deploy apresenta a demonstração. Para consultar o banco real, publique
FastAPI e use `/app/` na mesma origem ou configure um proxy HTTPS na hospedagem.

## Verificação no navegador

Conferidos filtros de produto/UF, limpeza de filtros, navegação, paginação
e telas de arquitetura. Layout de 390 px (375 px úteis com scrollbar) sem
transbordamento horizontal da página, inclusive na visualização de dados.


## Visual de relatório aprovado em 20/12/2026

Nova composição inspirada em relatórios Power BI: cabeçalho verde, canvas claro,
filtros à direita e abas inferiores (Visão geral, Preços, Análise regional,
Histórico, Dados e Pipeline). No celular, o painel de filtros começa recolhido.

Os tons verde, azul e amarelo são aproximações digitais inspiradas na marca,
não uma declaração de conformidade integral com um manual institucional.
A logomarca de referência vem do arquivo público oficial:
https://www.gov.br/observatorio/pt-br/assuntos/noticias/anp0912.png
O rodapé identifica o projeto independente de Giliardi Freitas.

Município e bandeira filtram demonstração e API. Selecionar um município também
seleciona sua UF, evitando homônimos de estados diferentes. A referência nacional
mantém o combustível/unidade e a bandeira, sem o recorte geográfico.
A demonstração continua sintética, agora com nomes de capitais em todas as UFs.

Conferidos no navegador: filtro combinado município/bandeira, limpeza, abas,
tabela e layout móvel de 390 px (375 px úteis), sem transbordamento horizontal
da página. Os testes de API e cálculos JavaScript também foram executados.
