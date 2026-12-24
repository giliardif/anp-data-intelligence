# Agendamento da coleta ANP

A API no Render atende consultas. O pipeline roda separadamente pelo GitHub Actions em `.github/workflows/anp-etl.yml`.

## Agenda

- Segunda-feira, 08h17, no fuso `America/Recife`.
- Também pode ser executado em **Actions → Coleta ANP → Run workflow**, na branch `main`.
- O coletor descobre o mês mais recente com os três grupos de CSV publicados pela ANP. Repetir a execução sobre o mesmo mês não duplica observações.
- Uma execução semanal verifica novas publicações; não significa que a ANP publica dados toda semana. Pode haver atraso no agendamento do GitHub.

## Ativação

1. Revise e incorpore o workflow à branch `main`. Agendamentos e o botão manual do GitHub Actions exigem que o arquivo exista na branch padrão.
2. Em **Settings → Secrets and variables → Actions**, crie o segredo de repositório `ANP_ETL_DATABASE_URL` com a URL PostgreSQL direta do banco `anp_pipeline` no Neon, incluindo TLS. Não coloque a URL em arquivo, commit, comentário ou log.
3. Confirme que GitHub Actions está habilitado para o repositório.
4. Dispare uma execução manual e confira o resultado em **Actions**. Depois consulte `https://anp-api.onrender.com/pipeline/status` e o painel publicado.

O workflow falha explicitamente se o segredo não estiver configurado. Usa apenas leitura do repositório e um runner temporário; o serviço web no Render continua responsável pela API. A base existente é preservada em caso de falha da importação. A execução importa o último mês completo publicado, sem preencher automaticamente meses antigos que não tenham sido carregados.

Para acompanhar espaço e limites do Neon Free, confira o projeto Neon antes de aumentar o histórico.
