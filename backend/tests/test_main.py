def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "Kostopia" in data["message"]


def test_health_check(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


from sqlalchemy.exc import SQLAlchemyError
from app.core.database import get_db
from app.main import app


def test_health_check_gagal_jika_database_tidak_tersedia(client):
    class DbRusak:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("database mati")

    def rusak_db():
        yield DbRusak()

    asli = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = rusak_db
    try:
        r = client.get("/api/v1/health")
        assert r.status_code == 503
        assert r.json()["detail"] == "Database tidak tersedia"
    finally:
        app.dependency_overrides[get_db] = asli


def test_cors_tanpa_credentials(client):
    r = client.options("/api/v1/health", headers={
        "Origin": "http://localhost", "Access-Control-Request-Method": "GET",
    })
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "*"
