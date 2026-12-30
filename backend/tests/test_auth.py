"""
Authentication endpoint tests.
"""
import pytest
from fastapi import status


def test_signup(client):
    """Test user registration."""
    response = client.post("/api/v1/auth/signup", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "testpassword123",
        "full_name": "Test User"
    })
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "access_token" in data
    assert data["user"]["username"] == "testuser"


def test_login(client):
    """Test user login."""
    # First signup
    client.post("/api/v1/auth/signup", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "testpassword123"
    })

    # Then login
    response = client.post("/api/v1/auth/login", data={
        "username": "testuser",
        "password": "testpassword123"
    })
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data


def test_login_invalid_credentials(client):
    """Test login with wrong password."""
    response = client.post("/api/v1/auth/login", data={
        "username": "nonexistent",
        "password": "wrongpassword"
    })
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
