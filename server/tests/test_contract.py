from typing import Any

import pytest
from httpx import AsyncClient

from app.contract import generated_files
from app.main import create_app

# §11 of the design document.
SPEC_ROUTES = {
    ("post", "/api/auth/invites/accept"),
    ("post", "/api/auth/login"),
    ("post", "/api/auth/logout"),
    ("get", "/api/me"),
    ("patch", "/api/me/settings"),
    ("post", "/api/sources/voice"),
    ("post", "/api/sources/text"),
    ("get", "/api/sources"),
    ("get", "/api/sources/{source_id}"),
    ("get", "/api/sources/{source_id}/audio"),
    ("post", "/api/sources/{source_id}/retry"),
    ("post", "/api/sources/{source_id}/confirm"),
    ("get", "/api/items"),
    ("post", "/api/items"),
    ("patch", "/api/items/{item_id}"),
    ("delete", "/api/items/{item_id}"),
    ("get", "/api/categories"),
    ("post", "/api/categories"),
    ("patch", "/api/categories/{category_id}"),
    ("get", "/api/push/vapid-public-key"),
    ("post", "/api/push/subscriptions"),
    ("delete", "/api/push/subscriptions/{subscription_id}"),
    ("get", "/api/export"),
    ("get", "/api/health"),
    ("get", "/api/readiness"),
}
IMPLEMENTED = {("get", "/api/health")}
SAMPLE_ID = "0193b2c4-0000-7000-8000-000000000000"


def _spec() -> dict[str, Any]:
    return create_app().openapi()


def test_generated_files_are_up_to_date() -> None:
    outdated = [
        str(path)
        for path, content in generated_files().items()
        if not path.exists() or path.read_text(encoding="utf-8") != content
    ]

    assert not outdated, f"run scripts/export_openapi.py; outdated: {outdated}"


def test_openapi_covers_spec_routes_exactly() -> None:
    routes = {
        (method, path) for path, operations in _spec()["paths"].items() for method in operations
    }

    assert routes == SPEC_ROUTES


def test_every_operation_documents_problem_errors() -> None:
    for path, operations in _spec()["paths"].items():
        for method, operation in operations.items():
            errors = {code: r for code, r in operation["responses"].items() if code >= "400"}
            if (method, path) == ("get", "/api/health"):
                continue
            assert "501" in errors, (method, path)
            for code, response in errors.items():
                if code == "503":
                    continue
                assert "application/problem+json" in response["content"], (method, path, code)


def test_field_formats() -> None:
    schemas = _spec()["components"]["schemas"]
    text_source = schemas["TextSourceCreate"]["properties"]
    draft = schemas["Draft"]["properties"]

    assert text_source["client_id"]["format"] == "uuid"
    assert text_source["recorded_at"]["format"] == "date-time"
    assert text_source["timezone"]["type"] == "string"
    assert draft["due_date"]["anyOf"][0]["format"] == "date"
    assert draft["due_at"]["anyOf"][0]["format"] == "date-time"
    assert draft["category_id"]["anyOf"][0]["format"] == "uuid"


@pytest.mark.parametrize(("method", "path"), sorted(SPEC_ROUTES - IMPLEMENTED))
async def test_stub_returns_not_implemented(client: AsyncClient, method: str, path: str) -> None:
    url = path.format(
        source_id=SAMPLE_ID, item_id=SAMPLE_ID, category_id=SAMPLE_ID, subscription_id=SAMPLE_ID
    )
    payloads: dict[str, Any] = {
        "/api/auth/invites/accept": {
            "invite_code": "x",
            "name": "a",
            "password": "12345678",
            "timezone": "Europe/Moscow",
        },
        "/api/auth/login": {"name": "a", "password": "p"},
        "/api/me/settings": {},
        "/api/sources/text": {
            "client_id": SAMPLE_ID,
            "recorded_at": "2026-12-03T21:15:00+03:00",
            "timezone": "Europe/Moscow",
            "text": "Купить кофе",
        },
        "/api/sources/{source_id}/confirm": {"items": []},
        "/api/items": {"kind": "note", "title": "Идея"},
        "/api/items/{item_id}": {},
        "/api/categories": {"name": "Дача"},
        "/api/categories/{category_id}": {},
        "/api/push/subscriptions": {
            "endpoint": "https://push.example/abc",
            "keys": {"p256dh": "k", "auth": "a"},
        },
    }
    kwargs: dict[str, Any] = {}
    if path == "/api/sources/voice":
        kwargs["data"] = {
            "client_id": SAMPLE_ID,
            "recorded_at": "2026-12-03T21:15:00+03:00",
            "timezone": "Europe/Moscow",
        }
        kwargs["files"] = {"file": ("a.webm", b"\x1a\x45\xdf\xa3", "audio/webm")}
    elif method in {"post", "patch"} and path in payloads:
        kwargs["json"] = payloads[path]

    response = await client.request(method.upper(), url, **kwargs)

    assert response.status_code == 501, response.text
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "not_implemented"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("timezone", "+03:00"),
        ("recorded_at", "2026-12-03T21:15:00"),
        ("client_id", "6ba7b810-9dad-11d1-80b4-00c04fd430c8"),
    ],
)
async def test_text_source_validation_is_problem(
    client: AsyncClient, field: str, value: str
) -> None:
    body = {
        "client_id": SAMPLE_ID,
        "recorded_at": "2026-12-03T21:15:00+03:00",
        "timezone": "Europe/Moscow",
        "text": "Купить кофе",
        field: value,
    }

    response = await client.post("/api/sources/text", json=body)

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    problem = response.json()
    assert problem["code"] == "validation_error"
    assert [p["name"] for p in problem["invalid_params"]] == [f"body.{field}"]


async def test_unknown_route_is_problem(client: AsyncClient) -> None:
    response = await client.get("/api/nope")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
