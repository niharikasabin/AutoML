"""
Dataset endpoint tests.
"""
import io
import pytest
from fastapi import status


def test_upload_dataset(client):
    """Test CSV upload."""
    # First login to get token
    client.post("/api/v1/auth/signup", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "testpassword123"
    })

    login_response = client.post("/api/v1/auth/login", data={
        "username": "testuser",
        "password": "testpassword123"
    })
    token = login_response.json()["access_token"]

    # Create test CSV
    csv_content = "feature1,feature2,target\n1,2,0\n3,4,1\n5,6,0\n7,8,1"
    csv_file = io.BytesIO(csv_content.encode())

    response = client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("test.csv", csv_file, "text/csv")}
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == "test"
    assert data["rows"] == 4
    assert data["columns"] == 3
