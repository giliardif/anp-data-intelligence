"""
Carga: lê o parquet tratado e popula o modelo dimensional
(dimensões + fato) no Postgres, evitando duplicar dimensões
já existentes (upsert simples via get_or_create).
"""
import logging
import os
from pathlib import Path

import config  # Load .env before reading DATABASE_URL.

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from models import Base, DimTempo, DimLocalidade, DimProduto, DimRevenda, FatoPreco

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_URL = config.database_url()


def get_engine():
    return create_engine(DATABASE_URL)


def init_db(engine):
    Base.metadata.create_all(engine)
    logger.info("Schema criado/verificado no banco.")


def get_or_create_tempo(session: Session, data) -> DimTempo:
    obj = session.query(DimTempo).filter_by(data=data.date()).first()
    if obj:
        return obj
    obj = DimTempo(
        data=data.date(),
        ano=data.year,
        mes=data.month,
        semana_do_ano=data.isocalendar()[1],
        dia_da_semana=data.weekday(),
    )
    session.add(obj)
    session.flush()
    return obj


def get_or_create_localidade(session: Session, regiao, estado, municipio) -> DimLocalidade:
    obj = session.query(DimLocalidade).filter_by(estado=estado, municipio=municipio).first()
    if obj:
        return obj
    obj = DimLocalidade(regiao=regiao, estado=estado, municipio=municipio)
    session.add(obj)
    session.flush()
    return obj


def get_or_create_produto(session: Session, nome) -> DimProduto:
    obj = session.query(DimProduto).filter_by(nome=nome).first()
    if obj:
        return obj
    obj = DimProduto(nome=nome)
    session.add(obj)
    session.flush()
    return obj


def get_or_create_revenda(session: Session, cnpj, razao_social, bandeira) -> DimRevenda:
    obj = session.query(DimRevenda).filter_by(cnpj=cnpj).first()
    if obj:
        return obj
    obj = DimRevenda(cnpj=cnpj, razao_social=razao_social, bandeira=bandeira)
    session.add(obj)
    session.flush()
    return obj


def load_dataframe(df: pd.DataFrame, session: Session) -> int:
    inseridos = 0
    for _, row in df.iterrows():
        tempo = get_or_create_tempo(session, row["data_coleta"])
        localidade = get_or_create_localidade(
            session, row.get("regiao", ""), row["estado"], row["municipio"]
        )
        produto = get_or_create_produto(session, row["produto"])
        revenda = get_or_create_revenda(
            session, row.get("cnpj", ""), row.get("razao_social", ""), row.get("bandeira")
        )

        existe = (
            session.query(FatoPreco)
            .filter_by(
                tempo_id=tempo.id,
                localidade_id=localidade.id,
                produto_id=produto.id,
                revenda_id=revenda.id,
            )
            .first()
        )
        if existe:
            continue

        fato = FatoPreco(
            tempo_id=tempo.id,
            localidade_id=localidade.id,
            produto_id=produto.id,
            revenda_id=revenda.id,
            preco_venda=row["preco_venda"],
            preco_compra=row.get("preco_compra"),
            unidade_medida=row.get("unidade_medida"),
        )
        session.add(fato)
        inseridos += 1

    session.commit()
    logger.info(f"{inseridos} novos registros de preço inseridos.")
    return inseridos


def run(parquet_path: Path):
    engine = get_engine()
    init_db(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    df = pd.read_parquet(parquet_path)
    try:
        load_dataframe(df, session)
    finally:
        session.close()


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        raise SystemExit("Uso: python load.py <caminho_para_parquet_tratado>")
    run(Path(sys.argv[1]))
