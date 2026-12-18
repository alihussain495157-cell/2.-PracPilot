import sqlite3
from functools import wraps

from flask import current_app, g, session, redirect, url_for, flash


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            timeout=10
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(error=None):
    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db():
    db = get_db()

    with current_app.open_resource("schema.sql") as schema:
        db.executescript(schema.read().decode("utf-8"))

    db.commit()


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if session.get("user_id") is None:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped_view
