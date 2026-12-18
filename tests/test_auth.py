
def test_register(client):

    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": "password123",
            "confirm_password": "password123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Dashboard" in response.data or b"Welcome" in response.data


def test_login(client):

    client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": "password123",
            "confirm_password": "password123"
        }
    )

    client.post("/logout")

    response = client.post(
        "/login",
        data={
            "email": "student@example.com",
            "password": "password123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Welcome back!" in response.data


def test_invalid_login(client):

    response = client.post(
        "/login",
        data={
            "email": "wrong@example.com",
            "password": "wrongpassword"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Incorrect email or password." in response.data


def test_dashboard_requires_login(client):

    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/login" in response.location


def test_logout(client):

    client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": "password123",
            "confirm_password": "password123"
        }
    )

    response = client.post(
        "/logout",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"You have been logged out." in response.data
