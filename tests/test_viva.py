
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


def create_practical(client):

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

        subject_id = subject["id"]

    client.post(
        "/practicals/add",
        data={
            "subject_id": str(subject_id),
            "title": "Introduction to C++",
            "objective": "Learn programming",
            "theory": "Basic concepts",
            "procedure": "Write code",
            "observations": "Successful",
            "result": "Completed"
        }
    )

    with client.application.app_context():
        from helpers import get_db

        practical = get_db().execute(
            "SELECT id FROM practicals"
        ).fetchone()

        return practical["id"]


def create_viva_question(client):

    practical_id = create_practical(client)

    client.post(
        f"/viva/add/{practical_id}",
        data={
            "question": "What is C++?",
            "answer": "C++ is a programming language."
        }
    )

    with client.application.app_context():
        from helpers import get_db

        question = get_db().execute(
            "SELECT id FROM viva_questions"
        ).fetchone()

        return question["id"]


def test_viva_requires_login(client):

    response = client.get("/viva")

    assert response.status_code == 302
    assert "/login" in response.location


def test_add_viva_question(client):

    register_user(client)

    practical_id = create_practical(client)

    response = client.post(
        f"/viva/add/{practical_id}",
        data={
            "question": "What is a variable?",
            "answer": "A variable stores data."
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"What is a variable?" in response.data


def test_edit_viva_question(client):

    register_user(client)

    question_id = create_viva_question(client)

    response = client.post(
        f"/viva/edit/{question_id}",
        data={
            "question": "What is an updated variable?",
            "answer": "It stores a value in memory."
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"What is an updated variable?" in response.data


def test_delete_viva_question(client):

    register_user(client)

    question_id = create_viva_question(client)

    response = client.post(
        f"/viva/delete/{question_id}",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Viva question deleted successfully!" in response.data
    assert b"What is C++?" not in response.data


def test_user_cannot_edit_another_users_question(client):

    register_user(client)

    question_id = create_viva_question(client)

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

    response = client.post(
        f"/viva/edit/{question_id}",
        data={
            "question": "Unauthorized update",
            "answer": "Unauthorized answer"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Viva question not found." in response.data
