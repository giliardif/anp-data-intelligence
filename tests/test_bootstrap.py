import importlib.util
from pathlib import Path

from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session

import load
from models import Base, FatoPreco, DimTempo, DimLocalidade, DimProduto, DimRevenda

spec = importlib.util.spec_from_file_location('bootstrap_database', Path(__file__).resolve().parents[1] / 'scripts' / 'bootstrap_database.py')
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)


def test_empty_database_runs_first_load(monkeypatch, tmp_path):
    url = f'sqlite:///{tmp_path / "empty.db"}'
    monkeypatch.setattr(load, 'get_engine', lambda: create_engine(url))
    called = []
    monkeypatch.setattr(bootstrap, 'run_pipeline', lambda: called.append(True) or {'status': 'completed'})
    assert bootstrap.bootstrap() is True
    assert called == [True]


def test_existing_observations_skip_seed_and_remain_unchanged(monkeypatch, tmp_path):
    from datetime import date
    url = f'sqlite:///{tmp_path / "existing.db"}'
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        session.add_all([
            DimTempo(id=1, data=date(2026,11,2), ano=2026, mes=11, semana_do_ano=45, dia_da_semana=0),
            DimProduto(id=1, nome='Gasolina'),
            DimLocalidade(id=1, regiao='NE', estado='PE', municipio='Recife'),
            DimRevenda(id=1, cnpj='00123456000199', razao_social='Posto'),
        ])
        session.flush()
        session.add(FatoPreco(tempo_id=1, produto_id=1, localidade_id=1, revenda_id=1, preco_venda=6.5))
    monkeypatch.setattr(load, 'get_engine', lambda: create_engine(url))
    def forbidden():
        raise AssertionError('Do not import into an existing database during deployment')
    monkeypatch.setattr(bootstrap, 'run_pipeline', forbidden)
    assert bootstrap.bootstrap() is False
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(FatoPreco)) == 1
    engine.dispose()
