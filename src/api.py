"""
API de consulta aos dados de preços de combustíveis.

Endpoints principais:
- GET /precos                -> lista preços com filtros
- GET /precos/media-por-estado -> preço médio agregado por estado
- GET /produtos               -> lista produtos disponíveis
"""
import os
from datetime import date
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

import config  # Load .env before reading DATABASE_URL.

from models import DimTempo, DimLocalidade, DimProduto, DimRevenda, FatoPreco

DATABASE_URL = config.database_url()

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

app = FastAPI(
    title="ANP Preços de Combustíveis API",
    description="API de consulta aos dados tratados da Série Histórica de Preços da ANP",
    version="0.1.0",
)


@app.get("/")
def root():
    return {"status": "ok", "docs": "/docs"}


@app.get("/produtos")
def listar_produtos():
    session = SessionLocal()
    try:
        produtos = session.query(DimProduto.nome).distinct().all()
        return [p[0] for p in produtos]
    finally:
        session.close()


@app.get("/precos")
def listar_precos(
    estado: Optional[str] = Query(None, description="Sigla do estado, ex: PE"),
    produto: Optional[str] = None,
    data_inicio: Optional[date] = None,
    data_fim: Optional[date] = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(status_code=422, detail="data_inicio deve ser anterior ou igual a data_fim")
    session = SessionLocal()
    try:
        q = (
            session.query(
                DimTempo.data,
                DimLocalidade.estado,
                DimLocalidade.municipio,
                DimProduto.nome.label("produto"),
                DimRevenda.bandeira,
                FatoPreco.preco_venda,
            )
            .join(DimTempo, FatoPreco.tempo_id == DimTempo.id)
            .join(DimLocalidade, FatoPreco.localidade_id == DimLocalidade.id)
            .join(DimProduto, FatoPreco.produto_id == DimProduto.id)
            .join(DimRevenda, FatoPreco.revenda_id == DimRevenda.id)
        )
        if estado:
            q = q.filter(DimLocalidade.estado == estado.upper())
        if produto:
            q = q.filter(DimProduto.nome.ilike(f"%{produto}%"))
        if data_inicio:
            q = q.filter(DimTempo.data >= data_inicio)
        if data_fim:
            q = q.filter(DimTempo.data <= data_fim)

        resultados = q.order_by(DimTempo.data.desc(), FatoPreco.id).offset(offset).limit(limit).all()
        return [
            {
                "data": r.data.isoformat(),
                "estado": r.estado,
                "municipio": r.municipio,
                "produto": r.produto,
                "bandeira": r.bandeira,
                "preco_venda": r.preco_venda,
            }
            for r in resultados
        ]
    finally:
        session.close()


@app.get("/precos/media-por-estado")
def media_por_estado(produto: Optional[str] = None):
    session = SessionLocal()
    try:
        q = (
            session.query(
                DimLocalidade.estado,
                func.avg(FatoPreco.preco_venda).label("preco_medio"),
                func.count(FatoPreco.id).label("qtd_registros"),
            )
            .join(DimLocalidade, FatoPreco.localidade_id == DimLocalidade.id)
            .join(DimProduto, FatoPreco.produto_id == DimProduto.id)
        )
        if produto:
            q = q.filter(DimProduto.nome.ilike(f"%{produto}%"))

        resultados = q.group_by(DimLocalidade.estado).order_by(DimLocalidade.estado).all()
        return [
            {"estado": r.estado, "preco_medio": round(r.preco_medio, 3), "qtd_registros": r.qtd_registros}
            for r in resultados
        ]
    finally:
        session.close()


@app.get("/dashboard/metadata")
def dashboard_metadata():
    from analytics import metadata
    with SessionLocal() as session:
        return metadata(session)


@app.get("/dashboard")
def dashboard_data(
    produto: str = Query(..., min_length=1),
    data_inicio: date = Query(...),
    data_fim: date = Query(...),
    unidade: Optional[str] = None,
    estado: Optional[str] = None,
    regiao: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    from analytics import dashboard
    with SessionLocal() as session:
        return dashboard(session, produto, unidade, regiao, estado, data_inicio, data_fim, page, page_size)


@app.get("/app/config.js", include_in_schema=False)
def frontend_runtime_config():
    from fastapi.responses import Response
    return Response("window.ANP_CONFIG=Object.freeze({apiBase:window.location.origin});", media_type="application/javascript", headers={"Cache-Control": "no-store"})


# The same origin serves the HTML and API, so browser integration needs no CORS.
from pathlib import Path
from fastapi.staticfiles import StaticFiles
app.mount("/app", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend", html=True), name="frontend")
