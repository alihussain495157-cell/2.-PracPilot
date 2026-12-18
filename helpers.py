
import sqlite3
import psycopg

from functools import wraps
from flask import current_app, g, session, redirect, url_for, flash


# PostgreSQL rows support both column names and numeric indexes
class HybridRow(dict):

    def __getitem__(self, key):

        if isinstance(key, int):
            return list(self.values())[key]

        return super().__getitem__(key)


def hybrid_row(cursor):

    if cursor.description is None:
        return None

    columns = [column.name for column in cursor.description]

    def make_row(values):
        return HybridRow(zip(columns, values))

    return make_row


# Simple adapter for PostgreSQL queries
class Database:

    def __init__(self, connection):
        self.connection = connection

    def execute(self, query, params=()):
        query = query.replace("?", "%s")
        return self.connection.execute(query, params)

    def commit(self):
        self.connection.commit()

    def close(self):
        self.connection.close()


def get_db():

    if "db" not in g:

        database_url = current_app.config.get("DATABASE_URL")

        if database_url:

            connection = psycopg.connect(
                database_url,
                row_factory=hybrid_row
            )

            g.db = Database(connection)

        else:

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

    if current_app.config.get("DATABASE_URL"):

        with current_app.open_resource("schema_postgres.sql") as schema:
            sql = schema.read().decode("utf-8")

        for statement in sql.split(";"):

            if statement.strip():
                db.execute(statement)

    else:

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
