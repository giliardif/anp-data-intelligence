"""
Modelo de dados - Schema dimensional (star schema)
para os preços de combustíveis da ANP.

Fato: FatoPreco (uma linha por coleta de preço)
Dimensões: DimTempo, DimLocalidade, DimProduto, DimRevenda
"""
from datetime import date
from sqlalchemy import (
    Column, Integer, String, Float, Date, ForeignKey, UniqueConstraint, DateTime
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class DimTempo(Base):
    __tablename__ = "dim_tempo"

    id = Column(Integer, primary_key=True)
    data = Column(Date, unique=True, nullable=False)
    ano = Column(Integer, nullable=False)
    mes = Column(Integer, nullable=False)
    semana_do_ano = Column(Integer, nullable=False)
    dia_da_semana = Column(Integer, nullable=False)


class DimLocalidade(Base):
    __tablename__ = "dim_localidade"

    id = Column(Integer, primary_key=True)
    regiao = Column(String(20), nullable=False)
    estado = Column(String(2), nullable=False)
    municipio = Column(String(100), nullable=False)

    __table_args__ = (
        UniqueConstraint("estado", "municipio", name="uq_localidade"),
    )


class DimProduto(Base):
    __tablename__ = "dim_produto"

    id = Column(Integer, primary_key=True)
    nome = Column(String(50), unique=True, nullable=False)  # ex: Gasolina Comum, Etanol, Diesel S10


class DimRevenda(Base):
    __tablename__ = "dim_revenda"

    id = Column(Integer, primary_key=True)
    cnpj = Column(String(18), unique=True, nullable=False)
    razao_social = Column(String(150), nullable=False)
    bandeira = Column(String(50))  # ex: Petrobras, Shell, Ipiranga, Bandeira Branca


class FatoPreco(Base):
    __tablename__ = "fato_preco"

    id = Column(Integer, primary_key=True)
    tempo_id = Column(Integer, ForeignKey("dim_tempo.id"), nullable=False)
    localidade_id = Column(Integer, ForeignKey("dim_localidade.id"), nullable=False)
    produto_id = Column(Integer, ForeignKey("dim_produto.id"), nullable=False)
    revenda_id = Column(Integer, ForeignKey("dim_revenda.id"), nullable=False)

    preco_venda = Column(Float, nullable=False)
    preco_compra = Column(Float, nullable=True)
    unidade_medida = Column(String(20))  # ex: R$/litro, R$/13kg

    tempo = relationship("DimTempo")
    localidade = relationship("DimLocalidade")
    produto = relationship("DimProduto")
    revenda = relationship("DimRevenda")

    __table_args__ = (
        UniqueConstraint(
            "tempo_id", "localidade_id", "produto_id", "revenda_id",
            name="uq_fato_preco"
        ),
    )


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id = Column(Integer, primary_key=True)
    status = Column(String(20), nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=False)
    finished_at = Column(DateTime(timezone=True))
    source_count = Column(Integer, nullable=False, default=0)
    rows_read = Column(Integer, nullable=False, default=0)
    rows_valid = Column(Integer, nullable=False, default=0)
    rows_inserted = Column(Integer, nullable=False, default=0)
    error_code = Column(String(80))
