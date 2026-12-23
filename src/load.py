"""Batch dimensional load. The caller owns the transaction."""
import logging
from pathlib import Path

import config
import pandas as pd
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from models import Base, DimTempo, DimLocalidade, DimProduto, DimRevenda, FatoPreco

logger = logging.getLogger(__name__)


def get_engine():
    return create_engine(config.database_url(), pool_pre_ping=True)


def init_db(engine):
    Base.metadata.create_all(engine)


def _insert(session, model, values):
    if not values:
        return 0
    dialect = session.bind.dialect.name
    factory = {'postgresql': pg_insert, 'sqlite': sqlite_insert}.get(dialect)
    if factory is None:
        raise ValueError('Carga suportada somente em PostgreSQL e SQLite (testes).')
    result = session.execute(factory(model.__table__).on_conflict_do_nothing().execution_options(preserve_rowcount=True), values)
    return result.rowcount


def load_dataframe(df: pd.DataFrame, session: Session) -> int:
    """Idempotent even across chunks; database constraints arbitrate duplicates."""
    if df.empty:
        return 0
    rows = df.astype(object).where(pd.notna(df), None).to_dict('records')
    times, places, products, stations = {}, {}, {}, {}
    for row in rows:
        day = row['data_coleta'].date()
        times[day] = dict(data=day, ano=day.year, mes=day.month,
                         semana_do_ano=day.isocalendar()[1], dia_da_semana=day.weekday())
        key = (row['estado'], row['municipio'])
        places[key] = dict(estado=key[0], municipio=key[1], regiao=row.get('regiao') or '')
        products[row['produto']] = dict(nome=row['produto'])
        stations[row['cnpj']] = dict(cnpj=row['cnpj'], razao_social=row['razao_social'], bandeira=row.get('bandeira'))
    for model, values in ((DimTempo, times), (DimLocalidade, places), (DimProduto, products), (DimRevenda, stations)):
        _insert(session, model, list(values.values()))
    times = {r.data: r.id for r in session.execute(select(DimTempo.id, DimTempo.data))}
    places = {(r.estado, r.municipio): r.id for r in session.execute(select(DimLocalidade.id, DimLocalidade.estado, DimLocalidade.municipio))}
    products = {r.nome: r.id for r in session.execute(select(DimProduto.id, DimProduto.nome))}
    stations = {r.cnpj: r.id for r in session.execute(select(DimRevenda.id, DimRevenda.cnpj))}
    facts = [dict(tempo_id=times[r['data_coleta'].date()], localidade_id=places[(r['estado'], r['municipio'])],
                  produto_id=products[r['produto']], revenda_id=stations[r['cnpj']],
                  preco_venda=r['preco_venda'], preco_compra=r.get('preco_compra'),
                  unidade_medida=r.get('unidade_medida')) for r in rows]
    inserted = _insert(session, FatoPreco, facts)
    logger.info('%s novas observações de %s linhas tratadas', inserted, len(rows))
    return inserted


def run(parquet_path: Path):
    engine = get_engine()
    try:
        init_db(engine)
        with Session(engine) as session, session.begin():
            return load_dataframe(pd.read_parquet(parquet_path), session)
    finally:
        engine.dispose()


if __name__ == '__main__':
    import sys
    if len(sys.argv) != 2:
        raise SystemExit('Uso: python src/load.py <parquet>')
    run(Path(sys.argv[1]))
