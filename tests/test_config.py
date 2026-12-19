import config


def test_postgres_driver_matches_installed_dependency(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost/test")
    assert config.database_url() == "postgresql+psycopg2://user:pass@localhost/test"


def test_explicit_driver_is_preserved(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    assert config.database_url() == "sqlite://"
