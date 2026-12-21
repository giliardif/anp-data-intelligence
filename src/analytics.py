"""Queries for the HTML dashboard; aggregate the entire selection, not a page."""
from datetime import date, timedelta
from fastapi import HTTPException
from sqlalchemy import func
from models import FatoPreco as F, DimTempo as T, DimLocalidade as L, DimProduto as P, DimRevenda as R


def base(session):
    return session.query(F).join(T, F.tempo_id == T.id).join(L, F.localidade_id == L.id).join(P, F.produto_id == P.id).join(R, F.revenda_id == R.id)


def metadata(session):
    products = session.query(P.nome, F.unidade_medida).join(F, F.produto_id == P.id).distinct().order_by(P.nome).all()
    dates = session.query(func.min(T.data), func.max(T.data)).join(F, F.tempo_id == T.id).one()
    locations = session.query(L.estado, L.regiao).join(F, F.localidade_id == L.id).distinct().order_by(L.estado).all()
    cities = session.query(L.municipio, L.estado).join(F, F.localidade_id == L.id).distinct().order_by(L.municipio, L.estado).all()
    brands = session.query(R.bandeira).join(F, F.revenda_id == R.id).filter(R.bandeira.isnot(None)).distinct().order_by(R.bandeira).all()
    return {"municipios": [{"nome": c[0], "estado": c[1]} for c in cities],
            "bandeiras": [b[0] for b in brands], "produtos": [{"nome": p[0], "unidade": p[1]} for p in products],
            "data_inicio": dates[0], "data_fim": dates[1],
            "localidades": [{"estado": l[0], "regiao": l[1]} for l in locations]}


def dashboard(session, produto, unidade, regiao, estado, inicio, fim, page, page_size, municipio=None, bandeira=None):
    if inicio > fim:
        raise HTTPException(422, "A data inicial deve ser anterior ou igual à final.")
    scope = base(session).filter(P.nome == produto)
    if unidade is not None:
        scope = scope.filter(F.unidade_medida == unidade)
    units = scope.with_entities(F.unidade_medida).distinct().all()
    if len(units) > 1:
        raise HTTPException(422, "Selecione uma unidade para comparar preços equivalentes.")
    unit = units[0][0] if units else unidade
    if bandeira:
        scope = scope.filter(R.bandeira == bandeira)
    national = scope.filter(T.data >= inicio, T.data <= fim).with_entities(func.avg(F.preco_venda)).scalar()
    if estado:
        scope = scope.filter(L.estado == estado.upper())
    if regiao:
        scope = scope.filter(L.regiao == regiao)
    if municipio:
        scope = scope.filter(L.municipio == municipio)
    current = scope.filter(T.data >= inicio, T.data <= fim)
    mean, minimum, maximum, count, stations = current.with_entities(
        func.avg(F.preco_venda), func.min(F.preco_venda), func.max(F.preco_venda),
        func.count(F.id), func.count(func.distinct(F.revenda_id))).one()
    length = (fim - inicio).days + 1
    previous = scope.filter(T.data >= inicio - timedelta(days=length), T.data < inicio).with_entities(func.avg(F.preco_venda)).scalar()
    variation = (mean / previous - 1) * 100 if mean is not None and previous and previous > 0 else None
    daily = current.with_entities(T.data, func.avg(F.preco_venda), func.count(F.id)).group_by(T.data).order_by(T.data).all()
    weeks = {}
    for day, value, size in daily:
        monday = day - timedelta(days=day.weekday())
        total, n = weeks.get(monday, (0, 0))
        weeks[monday] = (total + value * size, n + size)
    states = current.with_entities(L.estado, func.avg(F.preco_venda), func.count(F.id), func.count(func.distinct(F.revenda_id))).group_by(L.estado).order_by(L.estado).all()
    records = current.with_entities(T.data, L.estado, L.municipio, P.nome, R.bandeira, F.preco_venda, F.unidade_medida).order_by(T.data.desc(), F.id).offset((page-1)*page_size).limit(page_size).all()
    return {"produto": produto, "unidade": unit, "data_inicio": inicio, "data_fim": fim,
            "summary": {"mean": mean, "min": minimum, "max": maximum, "count": count, "stations": stations, "variation": variation, "national": national},
            "series": [{"date": day, "value": total/n} for day, (total, n) in sorted(weeks.items())],
            "states": [{"uf": uf, "mean": avg, "count": n, "stations": st} for uf, avg, n, st in states],
            "records": [{"date": d, "uf": uf, "city": city, "product": prod, "brand": brand, "price": price, "unit": u} for d, uf, city, prod, brand, price, u in records],
            "page": page, "page_size": page_size}

