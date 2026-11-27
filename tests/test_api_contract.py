from api.main import app


def test_api_routes_are_registered():
    paths = {route.path for route in app.routes}
    required = {
        "/health",
        "/ready",
        "/investigations",
        "/investigations/{investigation_id}",
        "/investigations/{investigation_id}/findings",
        "/investigations/{investigation_id}/verify",
        "/investigations/{investigation_id}/reconcile",
        "/investigations/{investigation_id}/reassess",
        "/investigations/{investigation_id}/report",
        "/findings",
        "/findings/{finding_id}",
        "/findings/{finding_id}/evidence",
        "/findings/{finding_id}/review",
        "/findings/{finding_id}/reviews",
        "/memory",
        "/audit-logs",
        "/reference-data/counts",
    }
    assert required.issubset(paths)


def test_api_docs_are_enabled():
    assert app.docs_url == "/docs"
    assert app.openapi_url == "/openapi.json"
