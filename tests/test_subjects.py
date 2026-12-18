
def register_user(client):

    client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": "password123",
            "confirm_password": "password123"
        }
    )


def test_subjects_requires_login(client):

    response = client.get("/subjects")

    assert response.status_code == 302
    assert "/login" in response.location


def test_add_subject(client):

    register_user(client)

    response = client.post(
        "/subjects/add",
        data={
            "name": "Programming Fundamentals",
            "code": "CS101",
            "semester": "1st Semester",
            "description": "Introduction to programming"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Programming Fundamentals" in response.data


def test_edit_subject(client):

    register_user(client)

    client.post(
        "/subjects/add",
        data={
            "name": "Programming Fundamentals",
            "code": "CS101",
            "semester": "1st Semester",
            "description": "Programming"
        }
    )

    with client.application.app_context():
        from helpers import get_db

        subject = get_db().execute(
            "SELECT id FROM subjects"
        ).fetchone()

        subject_id = subject["id"]

    response = client.post(
        f"/subjects/edit/{subject_id}",
        data={
            "name": "Updated Programming",
            "code": "CS101",
            "semester": "1st Semester",
            "description": "Updated description"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Updated Programming" in response.data


def test_delete_subject(client):

    register_user(client)

    client.post(
        "/subjects/add",
        data={
            "name": "Programming Fundamentals",
            "code": "CS101",
            "semester": "1st Semester",
            "description": "Programming"
        }
    )

    with client.application.app_context():
        from helpers import get_db

        subject = get_db().execute(
            "SELECT id FROM subjects"
        ).fetchone()

        subject_id = subject["id"]

    response = client.post(
        f"/subjects/delete/{subject_id}",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Programming Fundamentals" not in response.data
