import bcrypt
import jwt
import pytest
from sqlalchemy import select

from app.models import User


# =========================
# Registration
# =========================


def test_register_user_success(client, user_data):
    response = client.post(
        "/api/auth/register",
        json=user_data,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] is not None
    assert data["email"] == user_data["email"]
    assert data["role"] == "user"
    assert "password" not in data
    assert "hashed_password" not in data


def test_register_duplicate_email(client, registered_user):
    response = client.post(
        "/api/auth/register",
        json=registered_user,
    )

    assert response.status_code == 409


def test_password_is_hashed(client, db_session, registered_user):
    user = db_session.execute(
        select(User).where(
            User.email == registered_user["email"]
        )
    ).scalar_one()

    assert user.hashed_password != registered_user["password"]

    assert bcrypt.checkpw(
        registered_user["password"].encode("utf-8"),
        user.hashed_password.encode("utf-8"),
    )


def test_registration_cannot_create_admin(client, user_data):
    payload = {
        **user_data,
        "role": "admin",
    }

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code in (201, 422)

    if response.status_code == 201:
        assert response.json()["role"] == "user"


# =========================
# Login
# =========================


def test_login_returns_jwt(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json=registered_user,
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"].lower() == "bearer"

    token = data["access_token"]

    assert isinstance(token, str)
    assert len(token.split(".")) == 3

    claims = jwt.decode(
        token,
        options={"verify_signature": False},
    )

    assert claims.get("sub")
    assert claims.get("exp")
    assert claims["role"] == "user"


def test_login_wrong_password(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": registered_user["email"],
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_login_unregistered_email(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 401


# =========================
# JWT Authentication
# =========================


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/events",
        "/api/bookings",
    ],
)
def test_protected_route_without_token(client, endpoint):
    response = client.get(endpoint)

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/events",
        "/api/bookings",
    ],
)
def test_protected_route_with_invalid_token(client, endpoint):
    response = client.get(
        endpoint,
        headers={
            "Authorization": "Bearer invalid.jwt.token",
        },
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/events",
        "/api/bookings",
    ],
)
def test_protected_route_with_valid_token(
    client,
    auth_headers,
    endpoint,
):
    response = client.get(
        endpoint,
        headers=auth_headers,
    )

    assert response.status_code == 200


# =========================
# Role-Based Access Control
# =========================


def test_non_admin_cannot_create_event(client, auth_headers):
    response = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "title": "Tech Conference",
            "description": "Technology conference",
            "date": "2030-06-15T10:00:00",
            "venue": "Conference Hall",
            "total_tickets": 100,
            "price": 499.0,
        },
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_create_event(client):
    response = client.post(
        "/api/events",
        json={
            "title": "Tech Conference",
            "description": "Technology conference",
            "date": "2030-06-15T10:00:00",
            "venue": "Conference Hall",
            "total_tickets": 100,
            "price": 499.0,
        },
    )

    assert response.status_code == 401
