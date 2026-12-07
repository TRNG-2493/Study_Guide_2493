"""Section 7: the plan checks, the executor and the contract check, against a mocked API.

No model and no shop: `responses` (Week 7) answers every HTTP call.
"""
import pytest
import responses

from agents.api_request.agent import check_plan, coverage_problems
from api.contract import verify_contract
from api.executor import execute

BASE = "http://shop.test/api"
SPEC = {
    "paths": {"/orders/{id}": {"get": {"responses": {"200": {"$ref": "Order"}, "404": {}}}}},
    "schemas": {"Order": {"type": "object", "required": ["id", "status"],
                          "properties": {"id": {"type": "string"},
                                         "status": {"enum": ["processing", "shipped"]}}}},
}
GET_42 = {"id": "API-001", "method": "GET", "path_template": "/orders/{id}",
          "path": "/orders/42", "expected_status": 200, "purpose": "an existing order"}


@pytest.fixture(autouse=True)
def api_base(monkeypatch):
    monkeypatch.setenv("API_BASE_URL", BASE)
    monkeypatch.delenv("API_TOKEN", raising=False)


# ---------- the plan (no HTTP at all) ----------
def test_invented_endpoint_bad_status_and_credentials_are_reported():
    plan = {"requests": [
        {**GET_42, "id": "API-002", "method": "DELETE"},
        {**GET_42, "id": "API-003", "expected_status": 418},
        {**GET_42, "id": "API-004", "headers": {"Authorization": "Bearer secret"}},
    ]}
    assert check_plan(plan, SPEC) == ["API-002: DELETE /orders/{id} is not in the spec",
                                      "API-003: status 418 is not documented",
                                      "API-004: plans must not contain credentials"]


def test_missing_negative_request_is_reported():
    assert coverage_problems({"requests": [GET_42]}, SPEC) == ["GET /orders/{id} has no negative request"]


# ---------- the executor ----------
@responses.activate
def test_schema_violation_is_reported():
    responses.get(BASE + "/orders/42", json={"id": "42", "status": "refunded"})
    result = execute(GET_42, SPEC)
    assert result["problems"] == ["body: 'refunded' is not one of ['processing', 'shipped']"]


@responses.activate
def test_documented_404_passes():
    responses.get(BASE + "/orders/999", status=404, json={"error": "not found"})
    result = execute({**GET_42, "path": "/orders/999", "expected_status": 404}, SPEC)
    assert result["passed"]


@responses.activate
def test_wrong_status_is_reported():
    responses.get(BASE + "/orders/42", status=500, json={})
    assert execute(GET_42, SPEC)["problems"] == ["status 500, expected 200"]


@responses.activate
def test_token_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "test-token")
    responses.get(BASE + "/orders/42", json={"id": "42", "status": "shipped"})
    execute(GET_42, SPEC)
    assert responses.calls[0].request.headers["Authorization"] == "Bearer test-token"


# ---------- the contract ----------
@responses.activate
def test_contract_reports_what_the_consumer_cannot_use():
    contract = {"interactions": [
        {"request": {"method": "GET", "path": "/orders/42"},
         "response": {"status": 200, "fields": {"status": ["processing", "shipped"]}}},
        {"request": {"method": "GET", "path": "/orders/999"},
         "response": {"status": 404, "fields": {"error": "string"}}},
    ]}
    responses.get(BASE + "/orders/42", json={"id": "42", "status": "refunded"})
    responses.get(BASE + "/orders/999", status=404, json={"message": "not found"})
    assert verify_contract(contract, BASE) == [
        "GET /orders/42: 'status' is 'refunded'; the consumer only understands ['processing', 'shipped']",
        "GET /orders/999: field 'error' is missing"]
