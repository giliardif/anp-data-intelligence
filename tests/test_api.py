from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import api
from models import Base, DimTempo, DimLocalidade, DimProduto, DimRevenda, FatoPreco


@pytest.fixture
def client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as session:
        local = DimLocalidade(regiao="NE", estado="PE", municipio="Recife")
        product = DimProduto(nome="Gasolina")
        station = DimRevenda(cnpj="00123456000199", razao_social="Posto Exemplo")
        session.add_all([local, product, station])
        session.flush()
        for day in [1, 2, 3]:
            time = DimTempo(data=date(2026, 9, day), ano=2026, mes=9, semana_do_ano=36, dia_da_semana=day)
            session.add(time)
            session.flush()
            session.add(FatoPreco(tempo_id=time.id, localidade_id=local.id,
                                  produto_id=product.id, revenda_id=station.id, preco_venda=6.0 + day / 10))
        session.commit()
    monkeypatch.setattr(api, "SessionLocal", factory)
    with TestClient(api.app) as test_client:
        yield test_client
    engine.dispose()


@pytest.mark.parametrize("query", ["limit=-1", "limit=0", "limit=1001", "offset=-1",
                                        "data_inicio=2026-09-03&data_fim=2026-09-01"])
def test_rejects_invalid_pagination_and_period(client, query):
    assert client.get("/precos?" + query).status_code == 422


def test_pagination_is_stable_and_filters_work(client):
    first = client.get("/precos?limit=1").json()
    second = client.get("/precos?limit=1&offset=1").json()
    assert first[0]["data"] == "2026-09-03"
    assert second[0]["data"] == "2026-09-02"
    assert len(client.get("/precos?estado=pe&produto=gas&data_fim=2026-09-02").json()) == 2
    assert client.get("/precos?estado=SP").json() == []


def test_products_and_state_averages(client):
    assert client.get("/produtos").json() == ["Gasolina"]
    state = client.get("/precos/media-por-estado?produto=gas").json()[0]
    assert state["preco_medio"] == 6.2
    assert state["qtd_registros"] == 3


def test_dashboard_aggregates_entire_selection_not_just_page(client):
    url = '/dashboard?produto=Gasolina&data_inicio=2026-09-01&data_fim=2026-09-03&page_size=1'
    result = client.get(url).json()
    assert result['summary']['mean'] == pytest.approx(6.2)
    assert result['summary']['stations'] == 1
    assert result['summary']['count'] == 3
    assert len(result['records']) == 1
    assert result['records'][0]['date'] == '2026-09-03'
    second = client.get(url + '&page=2').json()
    assert second['summary'] == result['summary']
    assert second['records'][0]['date'] == '2026-09-02'
    assert result['series'][0]['value'] == pytest.approx(6.2)


def test_dashboard_compares_equal_period_and_keeps_national_reference(client):
    result = client.get('/dashboard?produto=Gasolina&data_inicio=2026-09-03&data_fim=2026-09-03&estado=PE').json()
    assert result['summary']['variation'] == pytest.approx((6.3/6.2-1)*100)
    empty = client.get('/dashboard?produto=Gasolina&data_inicio=2026-09-03&data_fim=2026-09-03&estado=SP').json()
    assert empty['summary']['count'] == 0
    assert empty['summary']['mean'] is None
    assert empty['summary']['national'] == 6.3
    assert empty['states'] == []


def test_dashboard_metadata_and_same_origin_frontend(client):
    result = client.get('/dashboard/metadata').json()
    assert result['produtos'] == [{'nome': 'Gasolina', 'unidade': None}]
    assert result['data_fim'] == '2026-09-03'
    assert client.get('/app/').status_code == 200
    assert 'window.location.origin' in client.get('/app/config.js').text


def test_dashboard_rejects_invalid_period_and_mixed_units(client):
    assert client.get('/dashboard?produto=Gasolina&data_inicio=2026-09-03&data_fim=2026-09-01').status_code == 422
    with api.SessionLocal() as session:
        row = session.query(FatoPreco).first()
        row.unidade_medida = 'R$/litro'
        session.commit()
    path = '/dashboard?produto=Gasolina&data_inicio=2026-09-01&data_fim=2026-09-03'
    assert client.get(path).status_code == 422
    result = client.get(path + '&unidade=R%24%2Flitro')
    assert result.status_code == 200
    assert result.json()['summary']['count'] == 1


def test_health_checks_database_without_exposing_connection_details(client, monkeypatch):
    assert client.get('/health/live').json() == {'status': 'ok'}
    assert client.get('/health/ready').json() == {'status': 'ready'}
    def broken():
        raise RuntimeError('sensitive connection error')
    monkeypatch.setattr(api, 'SessionLocal', broken)
    result = client.get('/health/ready')
    assert result.status_code == 503
    assert 'sensitive' not in result.text



def test_dashboard_city_and_brand_filters_and_metadata(client):
    with api.SessionLocal() as session:
        station = session.query(DimRevenda).first()
        station.bandeira = 'Marca A'
        other = DimRevenda(cnpj='00987654000122', razao_social='Posto B', bandeira='Marca B')
        city = DimLocalidade(regiao='NE', estado='PE', municipio='Olinda')
        session.add_all([other, city])
        session.flush()
        original = session.query(FatoPreco).first()
        session.add(FatoPreco(tempo_id=original.tempo_id, localidade_id=city.id,
                             produto_id=original.produto_id, revenda_id=other.id, preco_venda=9))
        session.commit()
    metadata = client.get('/dashboard/metadata').json()
    assert metadata['bandeiras'] == ['Marca A', 'Marca B']
    assert {'nome': 'Olinda', 'estado': 'PE'} in metadata['municipios']
    result = client.get('/dashboard', params={'produto': 'Gasolina', 'data_inicio': '2026-09-01',
        'data_fim': '2026-09-03', 'municipio': 'Recife', 'bandeira': 'Marca A'}).json()
    assert result['summary']['count'] == 3
    assert result['summary']['mean'] == pytest.approx(6.2)
    assert result['summary']['national'] == pytest.approx(6.2)
    assert all(r['city'] == 'Recife' and r['brand'] == 'Marca A' for r in result['records'])


def test_pipeline_status_never_run_and_completed(client):
    from datetime import datetime, timezone
    from models import PipelineRun
    assert client.get('/pipeline/status').json() == {'status': 'never_run', 'last_success': None}
    with api.SessionLocal() as session:
        session.add(PipelineRun(status='completed', started_at=datetime(2026, 12, 22, tzinfo=timezone.utc),
            finished_at=datetime(2026, 12, 22, 10, tzinfo=timezone.utc), source_count=3,
            rows_read=100, rows_valid=99, rows_inserted=98))
        session.commit()
    result = client.get('/pipeline/status').json()
    assert result['status'] == 'completed'
    assert result['rows_inserted'] == 98
    assert result['last_success'] is not None
    assert 'DATABASE_URL' not in str(result)


def test_readiness_rejects_missing_pipeline_schema(client):
    from models import PipelineRun
    PipelineRun.__table__.drop(api.SessionLocal.kw['bind'])
    assert client.get('/health/ready').status_code == 503


def test_failed_run_preserves_last_success(client):
    from datetime import datetime, timezone
    from models import PipelineRun
    moment = datetime(2026, 12, 22, tzinfo=timezone.utc)
    with api.SessionLocal() as session:
        session.add(PipelineRun(status='completed', started_at=moment, finished_at=moment))
        session.flush()
        session.add(PipelineRun(status='failed', started_at=moment, finished_at=moment, error_code='ValueError'))
        session.commit()
    response = client.get('/pipeline/status').json()
    assert response['status'] == 'failed'
    assert response['last_success'] is not None
    assert response['error_code'] == 'ValueError'
