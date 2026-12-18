
import pytest

from app import create_app
from helpers import init_db
from flask import session


@pytest.fixture
def app(tmp_path):

    app = create_app()

    app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-key",
        DATABASE=str(tmp_path / "test.db"),
        DATABASE_URL=None
    )

    with app.app_context():
        init_db()

    yield app


@pytest.fixture
def client(app):

    client = app.test_client()
    original_post = client.post

    def post_with_csrf(*args, **kwargs):

        with client.session_transaction() as sess:
            token = sess.get("csrf_token")

            if not token:
                token = "test-csrf-token"
                sess["csrf_token"] = token

        data = kwargs.get("data") or {}
        data = dict(data)
        data["csrf_token"] = token

        kwargs["data"] = data

        return original_post(*args, **kwargs)

    client.post = post_with_csrf

    return client
