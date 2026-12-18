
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


def create_subject(client):

    client.post(
        "/subjects/add",
        data={
            "name": "Programming Fundamentals",
            "code": "CS101",
            "semester": "1st Semester",
            "description": "Programming subject"
        }
    )

    with client.application.app_context():
        from helpers import get_db

        subject = get_db().execute(
            "SELECT id FROM subjects"
        ).fetchone()

        return subject["id"]


def create_practical(client):

    subject_id = create_subject(client)

    client.post(
        "/practicals/add",
        data={
            "subject_id": str(subject_id),
            "title": "Introduction to C++",
            "objective": "Learn basic programming",
            "theory": "Programming fundamentals",
            "procedure": "Write and run a program",
            "observations": "Program executed",
            "result": "Successful"
        }
    )

    with client.application.app_context():
        from helpers import get_db

        practical = get_db().execute(
            "SELECT id FROM practicals"
        ).fetchone()

        return practical["id"]


def test_practicals_requires_login(client):

    response = client.get("/practicals")

    assert response.status_code == 302
    assert "/login" in response.location


def test_add_practical(client):

    register_user(client)

    create_subject(client)

    response = client.post(
        "/practicals/add",
        data={
            "subject_id": "1",
            "title": "Introduction to C++",
            "objective": "Learn programming",
            "theory": "Basic concepts",
            "procedure": "Write code",
            "observations": "Successful execution",
            "result": "Completed"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Introduction to C++" in response.data


def test_view_practical(client):

    register_user(client)

    practical_id = create_practical(client)

    response = client.get(
        f"/practicals/{practical_id}"
    )

    assert response.status_code == 200
    assert b"Introduction to C++" in response.data


def test_edit_practical(client):

    register_user(client)

    practical_id = create_practical(client)

    with client.application.app_context():
        from helpers import get_db

        subject = get_db().execute(
            "SELECT id FROM subjects"
        ).fetchone()

        subject_id = subject["id"]

    response = client.post(
        f"/practicals/edit/{practical_id}",
        data={
            "subject_id": str(subject_id),
            "title": "Updated C++ Practical",
            "objective": "Updated objective",
            "theory": "Updated theory",
            "procedure": "Updated procedure",
            "observations": "Updated observations",
            "result": "Updated result"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Updated C++ Practical" in response.data


def test_change_practical_status(client):

    register_user(client)

    practical_id = create_practical(client)

    response = client.post(
        f"/practicals/status/{practical_id}",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Completed" in response.data


def test_delete_practical(client):

    register_user(client)

    practical_id = create_practical(client)

    response = client.post(
        f"/practicals/delete/{practical_id}",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Practical deleted successfully!" in response.data


def test_user_cannot_access_another_users_practical(client):

    register_user(client)

    practical_id = create_practical(client)

    client.post("/logout")

    client.post(
        "/register",
        data={
            "full_name": "Another Student",
            "email": "another@example.com",
            "password": "password123",
            "confirm_password": "password123"
        }
    )

    response = client.get(
        f"/practicals/{practical_id}",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Practical not found." in response.data
