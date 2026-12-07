"""W9 D3 section 7: the executor and response validators against a mocked API."""
import responses

from api.executor import BASE_URL, SPEC, execute


@responses.activate
def test_schema_violation_is_reported():
    responses.get(BASE_URL + "/orders/42",
                  json={"id": 42, "status": "refunded", "total": 10.5})
    result = execute({"id": "API-001", "method": "GET", "path_template": "/orders/{id}",
                      "path": "/orders/42", "expected_status": 200}, SPEC)
    assert not result["passed"]
    assert "'refunded' is not one of" in result["problems"][0]


@responses.activate
def test_documented_404_passes():
    responses.get(BASE_URL + "/orders/999", status=404, json={"error": "not found"})
    result = execute({"id": "API-005", "method": "GET", "path_template": "/orders/{id}",
                      "path": "/orders/999", "expected_status": 404}, SPEC)
    assert result["passed"]


@responses.activate
def test_wrong_status_is_reported():
    responses.post(BASE_URL + "/orders", status=500, json={})
    result = execute({"id": "API-002", "method": "POST", "path_template": "/orders",
                      "path": "/orders", "body": {"items": []}, "expected_status": 400}, SPEC)
    assert result["problems"] == ["status 500, expected 400"]


@responses.activate
def test_token_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "test-token")
    responses.get(BASE_URL + "/orders/42", json={"id": 42, "status": "paid", "total": 5})
    execute({"id": "API-001", "method": "GET", "path_template": "/orders/{id}",
             "path": "/orders/42", "expected_status": 200}, SPEC)
    assert responses.calls[0].request.headers["Authorization"] == "Bearer test-token"
