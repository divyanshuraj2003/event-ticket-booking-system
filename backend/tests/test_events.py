
import pytest
from sqlalchemy import select

from app.models import User


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------

@pytest.fixture
def admin_headers(client, db_session):
    credentials = {
        "email": "admin@example.com",
        "password": "AdminPassword123!",
    }

    response = client.post(
        "/api/auth/register",
        json=credentials,
    )

    assert response.status_code == 201

    admin = db_session.scalar(
        select(User).where(
            User.email == credentials["email"]
        )
    )

    assert admin is not None

    admin.role = "admin"
    db_session.commit()

    response = client.post(
        "/api/auth/login",
        json=credentials,
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            f"Bearer {response.json()['access_token']}"
        )
    }


@pytest.fixture
def event_data():
    return {
        "title": "Tech Conference",
        "description": "Annual technology conference",
        "date": "2099-06-15T10:00:00",
        "venue": "Conference Hall",
        "total_tickets": 100,
        "price": 499.0,
    }


@pytest.fixture
def created_event(client, admin_headers, event_data):
    response = client.post(
        "/api/events",
        json=event_data,
        headers=admin_headers,
    )

    assert response.status_code == 201

    return response.json()


# ------------------------------------------------------------------
# Listing events
# ------------------------------------------------------------------

def test_list_events_empty(client, auth_headers):
    response = client.get(
        "/api/events",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_events(
    client,
    auth_headers,
    admin_headers,
    created_event,
    event_data,
):
    second_event = {
        **event_data,
        "title": "AI Workshop",
    }

    response = client.post(
        "/api/events",
        json=second_event,
        headers=admin_headers,
    )

    assert response.status_code == 201

    second_event_id = response.json()["id"]

    response = client.get(
        "/api/events",
        headers=auth_headers,
    )

    assert response.status_code == 200

    events = response.json()

    assert len(events) == 2

    assert {event["id"] for event in events} == {
        created_event["id"],
        second_event_id,
    }


# ------------------------------------------------------------------
# Fetching a single event
# ------------------------------------------------------------------

def test_get_event_by_id(
    client,
    auth_headers,
    created_event,
):
    response = client.get(
        f"/api/events/{created_event['id']}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json() == created_event


def test_get_nonexistent_event(client, auth_headers):
    response = client.get(
        "/api/events/999999",
        headers=auth_headers,
    )

    assert response.status_code == 404


# ------------------------------------------------------------------
# Admin: Create event
# ------------------------------------------------------------------

def test_admin_can_create_event(
    client,
    admin_headers,
    event_data,
):
    response = client.post(
        "/api/events",
        json=event_data,
        headers=admin_headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert isinstance(data["id"], int)
    assert data["id"] > 0
    assert data["title"] == event_data["title"]
    assert data["description"] == event_data["description"]
    assert data["date"] == event_data["date"]
    assert data["venue"] == event_data["venue"]
    assert data["total_tickets"] == 100
    assert data["available_tickets"] == 100
    assert data["price"] == 499.0

    response = client.get(
        f"/api/events/{data['id']}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json() == data


# ------------------------------------------------------------------
# Admin: Update event
# ------------------------------------------------------------------

def test_admin_can_update_event(
    client,
    admin_headers,
    created_event,
    event_data,
):
    event_id = created_event["id"]

    updated_data = {
        **event_data,
        "title": "Updated Tech Conference",
        "description": "Updated conference description",
        "date": "2099-07-20T11:00:00",
        "venue": "New Conference Hall",
        "total_tickets": 150,
        "price": 599.0,
    }

    response = client.put(
        f"/api/events/{event_id}",
        json=updated_data,
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == event_id
    assert data["title"] == updated_data["title"]
    assert data["description"] == updated_data["description"]
    assert data["date"] == updated_data["date"]
    assert data["venue"] == updated_data["venue"]
    assert data["total_tickets"] == 150
    assert data["available_tickets"] == 150
    assert data["price"] == 599.0

    response = client.get(
        f"/api/events/{event_id}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json() == data


def test_admin_can_reduce_unbooked_event_capacity(
    client,
    admin_headers,
    created_event,
    event_data,
):
    response = client.put(
        f"/api/events/{created_event['id']}",
        json={
            **event_data,
            "total_tickets": 50,
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_tickets"] == 50
    assert response.json()["available_tickets"] == 50


def test_update_nonexistent_event(
    client,
    admin_headers,
    event_data,
):
    response = client.put(
        "/api/events/999999",
        json=event_data,
        headers=admin_headers,
    )

    assert response.status_code == 404


# ------------------------------------------------------------------
# Admin: Delete event
# ------------------------------------------------------------------

def test_admin_can_delete_event(
    client,
    admin_headers,
    auth_headers,
    created_event,
):
    event_id = created_event["id"]

    response = client.delete(
        f"/api/events/{event_id}",
        headers=admin_headers,
    )

    assert response.status_code == 204
    assert response.content == b""

    response = client.get(
        f"/api/events/{event_id}",
        headers=auth_headers,
    )

    assert response.status_code == 404

    response = client.get(
        "/api/events",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json() == []


def test_delete_nonexistent_event(client, admin_headers):
    response = client.delete(
        "/api/events/999999",
        headers=admin_headers,
    )

    assert response.status_code == 404


# ------------------------------------------------------------------
# RBAC: Reject non-admin mutations
# ------------------------------------------------------------------

def test_user_cannot_create_event(
    client,
    auth_headers,
    event_data,
):
    response = client.post(
        "/api/events",
        json=event_data,
        headers=auth_headers,
    )

    assert response.status_code == 403


def test_user_cannot_update_event(
    client,
    auth_headers,
    created_event,
    event_data,
):
    endpoint = f"/api/events/{created_event['id']}"

    response = client.put(
        endpoint,
        json={
            **event_data,
            "title": "Unauthorized update",
        },
        headers=auth_headers,
    )

    assert response.status_code == 403

    response = client.get(
        endpoint,
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json() == created_event


def test_user_cannot_delete_event(
    client,
    auth_headers,
    created_event,
):
    endpoint = f"/api/events/{created_event['id']}"

    response = client.delete(
        endpoint,
        headers=auth_headers,
    )

    assert response.status_code == 403

    response = client.get(
        endpoint,
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json() == created_event


# ------------------------------------------------------------------
# Authentication: Reject missing or invalid tokens
# ------------------------------------------------------------------

@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer invalid.jwt.token"},
    ],
    ids=["missing-token", "invalid-token"],
)
@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/events",
        "/api/events/999999",
    ],
)
def test_event_reads_require_authentication(
    client,
    endpoint,
    headers,
):
    response = client.get(
        endpoint,
        headers=headers,
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer invalid.jwt.token"},
    ],
    ids=["missing-token", "invalid-token"],
)
@pytest.mark.parametrize(
    "method, endpoint",
    [
        ("POST", "/api/events"),
        ("PUT", "/api/events/999999"),
        ("DELETE", "/api/events/999999"),
    ],
)
def test_event_mutations_require_authentication(
    client,
    event_data,
    method,
    endpoint,
    headers,
):
    request_kwargs = {"headers": headers}

    if method in ("POST", "PUT"):
        request_kwargs["json"] = event_data

    response = client.request(
        method,
        endpoint,
        **request_kwargs,
    )

    assert response.status_code == 401


# ------------------------------------------------------------------
# Event input validation
# ------------------------------------------------------------------

@pytest.mark.parametrize(
    "field, invalid_value",
    [
        ("title", ""),
        ("title", "   "),
        ("venue", ""),
        ("venue", "   "),
        ("date", "invalid-date"),
        ("date", "2000-01-01T10:00:00"),
        ("total_tickets", 0),
        ("total_tickets", -10),
        ("total_tickets", 10.5),
        ("price", -100.0),
    ],
)
def test_create_event_rejects_invalid_input(
    client,
    admin_headers,
    event_data,
    field,
    invalid_value,
):
    response = client.post(
        "/api/events",
        json={
            **event_data,
            field: invalid_value,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field",
    [
        "title",
        "date",
        "venue",
        "total_tickets",
        "price",
    ],
)
def test_create_event_rejects_missing_required_field(
    client,
    admin_headers,
    event_data,
    field,
):
    payload = event_data.copy()
    del payload[field]

    response = client.post(
        "/api/events",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field, invalid_value",
    [
        ("title", ""),
        ("title", "   "),
        ("venue", ""),
        ("venue", "   "),
        ("date", "invalid-date"),
        ("date", "2000-01-01T10:00:00"),
        ("total_tickets", 0),
        ("total_tickets", -10),
        ("total_tickets", 10.5),
        ("price", -100.0),
    ],
)
def test_update_event_rejects_invalid_input(
    client,
    admin_headers,
    created_event,
    event_data,
    field,
    invalid_value,
):
    endpoint = f"/api/events/{created_event['id']}"

    response = client.put(
        endpoint,
        json={
            **event_data,
            field: invalid_value,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422

    response = client.get(
        endpoint,
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json() == created_event


# ------------------------------------------------------------------
# Capacity and price constraints
# ------------------------------------------------------------------

def test_event_allows_minimum_ticket_capacity(
    client,
    admin_headers,
    event_data,
):
    response = client.post(
        "/api/events",
        json={
            **event_data,
            "total_tickets": 1,
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["total_tickets"] == 1
    assert response.json()["available_tickets"] == 1


def test_event_allows_free_tickets(
    client,
    admin_headers,
    event_data,
):
    response = client.post(
        "/api/events",
        json={
            **event_data,
            "price": 0.0,
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["price"] == 0.0


@pytest.mark.parametrize("available_tickets", [-1, 50, 101])
def test_create_event_rejects_manual_available_tickets(
    client,
    admin_headers,
    event_data,
    available_tickets,
):
    response = client.post(
        "/api/events",
        json={
            **event_data,
            "available_tickets": available_tickets,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


@pytest.mark.parametrize("available_tickets", [-1, 50, 101])
def test_update_event_rejects_manual_available_tickets(
    client,
    admin_headers,
    created_event,
    event_data,
    available_tickets,
):
    endpoint = f"/api/events/{created_event['id']}"

    response = client.put(
        endpoint,
        json={
            **event_data,
            "available_tickets": available_tickets,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422

    response = client.get(
        endpoint,
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json() == created_event
