import pytest
from backend.live import database_url

@pytest.mark.parametrize('prefix', ['postgres://', 'postgresql://', 'postgresql+psycopg://'])
def test_render_postgres_url(prefix):
    assert database_url(prefix + 'user:password@db/app?sslmode=require') == 'postgresql+psycopg://user:password@db/app?sslmode=require'

@pytest.mark.parametrize('url', ['', 'sqlite://', 'sqlite:///ephemeral.db', 'mysql://db/app'])
def test_live_rejects_ephemeral_or_wrong_database(url):
    with pytest.raises(RuntimeError):
        database_url(url)
