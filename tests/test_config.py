import config


def test_postgres_driver_matches_installed_dependency(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost/test")
    assert config.database_url() == "postgresql+psycopg2://user:pass@localhost/test"


def test_explicit_driver_is_preserved(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    assert config.database_url() == "sqlite://"


def test_render_postgres_alias_uses_installed_driver(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@localhost/test")
    assert config.database_url() == "postgresql+psycopg2://user:pass@localhost/test"


def test_neon_connection_preserves_tls_and_encoded_credentials(monkeypatch):
    source = 'postgresql://anp:pass%40word@ep-example.us-west-2.aws.neon.tech/anp_pipeline?sslmode=require&channel_binding=require'
    monkeypatch.setenv('DATABASE_URL', source)
    assert config.database_url() == source.replace('postgresql://', 'postgresql+psycopg2://', 1)
