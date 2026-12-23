import pandas as pd
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

import extract
import load
from models import Base, FatoPreco, DimRevenda, PipelineRun
import pipeline
from sources import discover_monthly_sources
from transform import clean, iter_raw_csv


def fixture_frame():
    return clean(pd.DataFrame([dict(data_coleta='02/11/2026', preco_venda='6,49',
        municipio='Recife', produto='GASOLINA', estado='PE', cnpj='00.123.456/0001-99',
        razao_social='Posto Exemplo', regiao='NE', preco_compra=None, unidade_medida='R$ / litro')]))


def test_discovery_uses_complete_month_and_never_invents_urls():
    root = 'https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan/'
    urls = [f'{root}2026/11-{group}.csv' for group in ('gasolina-etanol', 'diesel-gnv', 'glp')]
    urls += [f'{root}2026/12-glp.csv', f'https://other.example/anp/x/shpc/dsan/2027/01-glp.csv']
    assert discover_monthly_sources(''.join(f'<a href="{url}">CSV</a>' for url in urls)) == urls[:3]
    with pytest.raises(ValueError, match='mês completo'):
        discover_monthly_sources('<a href="/missing.csv">CSV</a>')


def test_loader_repeated_chunks_are_idempotent_and_transactional(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path / "test.db"}')
    Base.metadata.create_all(engine)
    df = fixture_frame()
    with Session(engine) as session, session.begin():
        assert load.load_dataframe(df, session) == 1
        assert load.load_dataframe(df, session) == 0
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(FatoPreco)) == 1
        assert session.scalar(select(DimRevenda.cnpj)) == '00123456000199'
    df['data_coleta'] += pd.Timedelta(days=1)
    with pytest.raises(RuntimeError):
        with Session(engine) as session, session.begin():
            assert load.load_dataframe(df, session) == 1
            raise RuntimeError('simulate failure')
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(FatoPreco)) == 1
    engine.dispose()


def configure_pipeline(monkeypatch, tmp_path):
    url = f'sqlite:///{tmp_path / "pipeline.db"}'
    monkeypatch.setenv('DATABASE_URL', url)
    monkeypatch.setattr(pipeline, 'discover_monthly_sources', lambda: ['source-one', 'source-two'])
    monkeypatch.delenv('ANP_CSV_URL', raising=False)
    paths = []
    def download(url):
        path = tmp_path / (url + '.csv')
        path.write_text('test')
        paths.append(path)
        return path
    monkeypatch.setattr(extract, 'download_csv', download)
    raw = fixture_frame()
    monkeypatch.setattr(pipeline.transform, 'iter_raw_csv', lambda path: iter([raw]))
    return create_engine(url), paths


def test_complete_release_is_committed_and_reimport_adds_no_duplicates(monkeypatch, tmp_path):
    engine, paths = configure_pipeline(monkeypatch, tmp_path)
    result = pipeline.run_pipeline()
    assert result['rows_inserted'] == 1
    assert result['rows_read'] == 2
    assert pipeline.run_pipeline()['rows_inserted'] == 0
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(FatoPreco)) == 1
        assert session.scalars(select(PipelineRun.status)).all() == ['completed', 'completed']
    assert all(not path.exists() for path in paths)
    engine.dispose()


def test_failure_in_second_source_rolls_back_first_source(monkeypatch, tmp_path):
    engine, paths = configure_pipeline(monkeypatch, tmp_path)
    def chunks(path):
        if path.name == 'source-two.csv':
            raise ValueError('source schema changed')
        yield fixture_frame()
    monkeypatch.setattr(pipeline.transform, 'iter_raw_csv', chunks)
    with pytest.raises(ValueError):
        pipeline.run_pipeline()
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(FatoPreco)) == 0
        run = session.scalar(select(PipelineRun))
        assert run.status == 'failed'
        assert run.error_code == 'ValueError'
    assert all(not path.exists() for path in paths)
    engine.dispose()


def test_dry_run_never_opens_database(monkeypatch, tmp_path):
    engine, _ = configure_pipeline(monkeypatch, tmp_path)
    def forbidden():
        raise AssertionError('must not open database')
    monkeypatch.setattr(load, 'get_engine', forbidden)
    assert pipeline.run_pipeline(dry_run=True)['rows_valid'] == 2
    engine.dispose()


def test_utf8_bom_csv_can_be_processed_in_small_chunks(tmp_path):
    path = tmp_path / 'utf8.csv'
    path.write_text('Regiao - Sigla;Estado - Sigla;Municipio;Revenda;CNPJ da Revenda;Produto;Data da Coleta;Valor de Venda\n'
        'NE;PE;JABOATÃO;POSTO;00123456000199;GASOLINA;02/11/2026;6,49\n', encoding='utf-8-sig')
    result = clean(next(iter_raw_csv(path, chunksize=1)))
    assert result.iloc[0].municipio == 'Jaboatão'
    assert result.iloc[0].preco_venda == 6.49


def test_interrupted_download_does_not_replace_existing_file(monkeypatch, tmp_path):
    monkeypatch.setattr(extract, 'RAW_DIR', tmp_path)
    dest = tmp_path / 'existing.csv'
    dest.write_text('old content')
    class Response:
        headers = {}
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def raise_for_status(self): pass
        def iter_content(self, chunk_size):
            yield b'partial content'
            raise TimeoutError('network interrupted')
    monkeypatch.setattr(extract.requests, 'get', lambda *a, **kw: Response())
    with pytest.raises(TimeoutError):
        extract.download_csv('https://example.test/data.csv', 'existing.csv')
    assert dest.read_text() == 'old content'
    assert list(tmp_path.glob('*.part')) == []
