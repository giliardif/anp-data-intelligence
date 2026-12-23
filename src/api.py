"""
API de consulta aos dados de preços de combustíveis.

Endpoints principais:
- GET /precos                -> lista preços com filtros
- GET /precos/media-por-estado -> preço médio agregado por estado
- GET /produtos               -> lista produtos disponíveis
"""
import os
from contextlib import asynccontextmanager
from datetime import date
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

import config  # Load .env before reading DATABASE_URL.

from models import Base, DimTempo, DimLocalidade, DimProduto, DimRevenda, FatoPreco, PipelineRun

DATABASE_URL = config.database_url()

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)

@asynccontextmanager
async def lifespan(app):
    if os.getenv("AUTO_CREATE_SCHEMA", "false").lower() == "true":
        Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(
    title="ANP Preços de Combustíveis API",
    description="API de consulta aos dados tratados da Série Histórica de Preços da ANP",
    version="1.0.0",
    lifespan=lifespan,
)


from fastapi.middleware.cors import CORSMiddleware
allowed_origins = [value.strip() for value in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if value.strip()]
if allowed_origins:
    app.add_middleware(CORSMiddleware, allow_origins=allowed_origins,
                       allow_credentials=False, allow_methods=["GET"], allow_headers=["Accept"])


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    try:
        with SessionLocal() as session:
            session.query(FatoPreco.id).limit(1).all()
            session.query(PipelineRun.id).limit(1).all()
        return {"status": "ready"}
    except Exception:
        raise HTTPException(503, "Banco de dados indisponível")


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


@app.get("/pipeline/status")
def pipeline_status():
    """Public operational summary, with no source URLs or credentials."""
    with SessionLocal() as session:
        run = session.query(PipelineRun).order_by(PipelineRun.id.desc()).first()
        if run is None:
            return {"status": "never_run", "last_success": None}
        success = session.query(PipelineRun).filter_by(status="completed").order_by(PipelineRun.id.desc()).first()
        return {"id": run.id, "status": run.status, "started_at": run.started_at,
                "finished_at": run.finished_at, "last_success": success.finished_at if success else None,
                "source_count": run.source_count, "rows_read": run.rows_read,
                "rows_valid": run.rows_valid, "rows_inserted": run.rows_inserted,
                "error_code": run.error_code}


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
    municipio: Optional[str] = None,
    bandeira: Optional[str] = None,
    regiao: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    from analytics import dashboard
    with SessionLocal() as session:
        return dashboard(session, produto, unidade, regiao, estado, data_inicio, data_fim, page, page_size, municipio=municipio, bandeira=bandeira)


@app.get("/app/config.js", include_in_schema=False)
def frontend_runtime_config():
    from fastapi.responses import Response
    return Response("window.ANP_CONFIG=Object.freeze({apiBase:window.location.origin});", media_type="application/javascript", headers={"Cache-Control": "no-store"})


# The same origin serves the HTML and API, so browser integration needs no CORS.
from pathlib import Path
from fastapi.staticfiles import StaticFiles
app.mount("/app", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend", html=True), name="frontend")

