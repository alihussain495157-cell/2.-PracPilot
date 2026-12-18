"""
PracPilot - Your Academic Practical Companion.
Main Flask application.
"""

import os
import re
import secrets
import hmac

from flask import (
    Flask,
    render_template,
    jsonify,
    request,
    redirect,
    url_for,
    flash,
    session
)

from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from helpers import close_db, init_db, get_db, login_required


def generate_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    return session["csrf_token"]


def validate_csrf_token(token):

    session_token = session.get("csrf_token")

    if not session_token or not token:
        return False

    return hmac.compare_digest(session_token, token)

def create_app():

    app = Flask(__name__, instance_relative_config=True)

    app.config.from_object(Config)

    app.jinja_env.globals["csrf_token"] = generate_csrf_token
    @app.before_request
    def csrf_protect():

        if request.method == "POST":

            token = request.form.get("csrf_token")

            if not validate_csrf_token(token):
                return "CSRF token missing or invalid.", 400

    if not app.config.get("DATABASE_URL"):
        os.makedirs(app.instance_path, exist_ok=True)

    app.teardown_appcontext(close_db)

    # Database initialization
    @app.cli.command("init-db")
    def initialize_database():
        init_db()
        print("PracPilot database initialized successfully.")

    # Home
    @app.route("/")
    def index():
        return render_template("index.html")

    # Registration
    @app.route("/register", methods=["GET", "POST"])
    def register():

        if session.get("user_id"):
            return redirect(url_for("dashboard"))

        if request.method == "POST":

            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            error = None

            if not full_name or not email or not password:
                error = "All fields are required."

            elif len(full_name) > 100:
                error = "Full name is too long."

            elif not re.fullmatch(
                r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+",
                email
            ):
                error = "Please enter a valid email address."

            elif len(password) < 8:
                error = "Password must contain at least 8 characters."

            elif len(password) > 128:
                error = "Password is too long."

            elif password != confirm_password:
                error = "Passwords do not match."

            if error is None:

                db = get_db()

                existing_user = db.execute(
                    "SELECT id FROM users WHERE email = ?",
                    (email,)
                ).fetchone()

                if existing_user:
                    error = "An account with this email already exists."

                else:

                    password_hash = generate_password_hash(password)

                    cursor = db.execute(
                       """
                       INSERT INTO users (full_name, email, password_hash)
                       VALUES (?, ?, ?)
                       RETURNING id
                       """,
                       (full_name, email, password_hash)
                     )

                    user_id = cursor.fetchone()["id"]

                    db.commit()

                    session.clear()
                    session.permanent = True
                    session["user_id"] = user_id

                    flash("Account created successfully!", "success")

                    return redirect(url_for("dashboard"))

            flash(error, "danger")

        return render_template("register.html")

    # Login
    @app.route("/login", methods=["GET", "POST"])
    def login():

        if session.get("user_id"):
            return redirect(url_for("dashboard"))

        if request.method == "POST":

            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            error = None

            if not email or not password:
                error = "Email and password are required."

            if error is None:

                user = get_db().execute(
                    """
                    SELECT id, full_name, email, password_hash
                    FROM users
                    WHERE email = ?
                    """,
                    (email,)
                ).fetchone()

                if user is None or not check_password_hash(
                    user["password_hash"], password
                ):
                    error = "Incorrect email or password."

            if error is None:

                session.clear()
                session.permanent = True
                session["user_id"] = user["id"]

                flash("Welcome back!", "success")

                return redirect(url_for("dashboard"))

            flash(error, "danger")

        return render_template("login.html")

        # Dashboard
    @app.route("/dashboard")
    @login_required
    def dashboard():

        db = get_db()

        user = db.execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        if user is None:
            session.clear()
            return redirect(url_for("login"))

        user_id = user["id"]

        # Subject statistics
        total_subjects = db.execute(
            """
            SELECT COUNT(*)
            FROM subjects
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()[0]

        # Practical statistics
        practical_stats = db.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(
                    CASE WHEN p.status = 'completed'
                    THEN 1 ELSE 0 END
                ) AS completed
            FROM practicals p
            JOIN subjects s ON p.subject_id = s.id
            WHERE s.user_id = ?
            """,
            (user_id,)
        ).fetchone()

        total_practicals = practical_stats["total"]
        completed_practicals = practical_stats["completed"] or 0

        pending_practicals = (
            total_practicals - completed_practicals
        )

        # Recent practicals
        recent_practicals = db.execute(
            """
            SELECT
                p.id,
                p.title,
                p.status,
                p.created_at,
                s.name AS subject_name
            FROM practicals p
            JOIN subjects s ON p.subject_id = s.id
            WHERE s.user_id = ?
            ORDER BY p.created_at DESC
            LIMIT 5
            """,
            (user_id,)
        ).fetchall()


        # Viva statistics
        total_viva_questions = db.execute(
            """
            SELECT COUNT(*)
            FROM viva_questions v
            JOIN practicals p ON v.practical_id = p.id
            JOIN subjects s ON p.subject_id = s.id
            WHERE s.user_id = ?
            """,
            (user_id,)
        ).fetchone()[0]

        # Recent viva questions
        recent_viva_questions = db.execute(
            """
            SELECT
                v.id,
                v.question,
                v.created_at,
                p.title AS practical_title
            FROM viva_questions v
            JOIN practicals p ON v.practical_id = p.id
            JOIN subjects s ON p.subject_id = s.id
            WHERE s.user_id = ?
            ORDER BY v.created_at DESC
            LIMIT 5
            """,
            (user_id,)
        ).fetchall()



        return render_template(
            "dashboard.html",
            user=user,
            total_subjects=total_subjects,
            total_practicals=total_practicals,
            completed_practicals=completed_practicals,
            pending_practicals=pending_practicals,
            recent_practicals=recent_practicals,
            total_viva_questions=total_viva_questions,
            recent_viva_questions=recent_viva_questions
        )





    # Subjects
    @app.route("/subjects")
    @login_required
    def subjects():

        db = get_db()

        user = db.execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        subjects = db.execute(
            """
            SELECT *
            FROM subjects
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (session["user_id"],)
        ).fetchall()

        return render_template(
            "subjects.html",
            user=user,
            subjects=subjects
        )


    # Add Subject
    @app.route("/subjects/add", methods=["GET", "POST"])
    @login_required
    def add_subject():

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            code = request.form.get("code", "").strip()
            semester = request.form.get("semester", "").strip()
            description = request.form.get("description", "").strip()

            error = None

            if not name:
                error = "Subject name is required."

            elif len(name) > 100:
                error = "Subject name is too long."

            if error is None:

                db = get_db()

                if code:
                    existing_subject = db.execute(
                        """
                        SELECT id
                        FROM subjects
                        WHERE user_id = ? AND code = ?
                        """,
                        (session["user_id"], code)
                    ).fetchone()

                    if existing_subject:
                        error = "This subject code already exists."

                if error is None:

                    db.execute(
                        """
                        INSERT INTO subjects
                        (user_id, name, code, semester, description)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            session["user_id"],
                            name,
                            code or None,
                            semester or None,
                            description or None
                        )
                    )

                    db.commit()

                    flash("Subject added successfully!", "success")

                    return redirect(url_for("subjects"))

            flash(error, "danger")

        user = get_db().execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        return render_template(
            "add_subject.html",
            user=user
        )






    # Edit Subject
    @app.route("/subjects/edit/<int:subject_id>", methods=["GET", "POST"])
    @login_required
    def edit_subject(subject_id):

        db = get_db()

        subject = db.execute(
            """
            SELECT *
            FROM subjects
            WHERE id = ? AND user_id = ?
            """,
            (subject_id, session["user_id"])
        ).fetchone()

        if subject is None:
            flash("Subject not found.", "danger")
            return redirect(url_for("subjects"))

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            code = request.form.get("code", "").strip()
            semester = request.form.get("semester", "").strip()
            description = request.form.get("description", "").strip()

            error = None

            if not name:
                error = "Subject name is required."

            elif len(name) > 100:
                error = "Subject name is too long."

            if error is None and code:

                existing_subject = db.execute(
                    """
                    SELECT id
                    FROM subjects
                    WHERE user_id = ? AND code = ? AND id != ?
                    """,
                    (session["user_id"], code, subject_id)
                ).fetchone()

                if existing_subject:
                    error = "This subject code already exists."

            if error is None:

                db.execute(
                    """
                    UPDATE subjects
                    SET name = ?,
                        code = ?,
                        semester = ?,
                        description = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        name,
                        code or None,
                        semester or None,
                        description or None,
                        subject_id,
                        session["user_id"]
                    )
                )

                db.commit()

                flash("Subject updated successfully!", "success")

                return redirect(url_for("subjects"))

            flash(error, "danger")

        return render_template(
            "edit_subject.html",
            user=db.execute(
                """
                SELECT id, full_name, email
                FROM users
                WHERE id = ?
                """,
                (session["user_id"],)
            ).fetchone(),
            subject=subject
        )


    # Delete Subject
    @app.route("/subjects/delete/<int:subject_id>", methods=["POST"])
    @login_required
    def delete_subject(subject_id):

        db = get_db()

        subject = db.execute(
            """
            SELECT id
            FROM subjects
            WHERE id = ? AND user_id = ?
            """,
            (subject_id, session["user_id"])
        ).fetchone()

        if subject is None:
            flash("Subject not found.", "danger")

        else:

            db.execute(
                """
                DELETE FROM subjects
                WHERE id = ? AND user_id = ?
                """,
                (subject_id, session["user_id"])
            )

            db.commit()

            flash("Subject deleted successfully!", "success")

        return redirect(url_for("subjects"))



    # Practicals
    @app.route("/practicals")
    @login_required
    def practicals():

        db = get_db()

        user = db.execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        practicals = db.execute(
            """
            SELECT
                p.id,
                p.title,
                p.status,
                p.created_at,
                s.name AS subject_name
            FROM practicals p
            JOIN subjects s ON p.subject_id = s.id
            WHERE s.user_id = ?
            ORDER BY p.created_at DESC
            """,
            (session["user_id"],)
        ).fetchall()

        return render_template(
            "practicals.html",
            user=user,
            practicals=practicals
        )


    # Add Practical
    @app.route("/practicals/add", methods=["GET", "POST"])
    @login_required
    def add_practical():

        db = get_db()

        subjects = db.execute(
            """
            SELECT id, name
            FROM subjects
            WHERE user_id = ?
            ORDER BY name
            """,
            (session["user_id"],)
        ).fetchall()

        if request.method == "POST":

            subject_id = request.form.get("subject_id", "")
            title = request.form.get("title", "").strip()
            objective = request.form.get("objective", "").strip()
            theory = request.form.get("theory", "").strip()
            procedure = request.form.get("procedure", "").strip()
            observations = request.form.get("observations", "").strip()
            result = request.form.get("result", "").strip()

            error = None

            if not subject_id or not title:
                error = "Subject and practical title are required."

            elif len(title) > 150:
                error = "Practical title is too long."

            if error is None:

                subject = db.execute(
                    """
                    SELECT id
                    FROM subjects
                    WHERE id = ? AND user_id = ?
                    """,
                    (subject_id, session["user_id"])
                ).fetchone()

                if subject is None:
                    error = "Please select a valid subject."

            if error is None:

                db.execute(
                    """
                    INSERT INTO practicals
                    (
                        subject_id,
                        title,
                        objective,
                        theory,
                        procedure,
                        observations,
                        result
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        subject_id,
                        title,
                        objective,
                        theory,
                        procedure,
                        observations,
                        result
                    )
                )

                db.commit()

                flash("Practical added successfully!", "success")

                return redirect(url_for("practicals"))

            flash(error, "danger")

        user = db.execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        return render_template(
            "add_practical.html",
            user=user,
            subjects=subjects
        )




    # Practical Details
    @app.route("/practicals/<int:practical_id>")
    @login_required
    def practical_detail(practical_id):

        db = get_db()

        practical = db.execute(
            """
            SELECT
                p.*,
                s.name AS subject_name
            FROM practicals p
            JOIN subjects s ON p.subject_id = s.id
            WHERE p.id = ? AND s.user_id = ?
            """,
            (practical_id, session["user_id"])
        ).fetchone()

        if practical is None:
            flash("Practical not found.", "danger")
            return redirect(url_for("practicals"))

        user = db.execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        return render_template(
            "practical_detail.html",
            user=user,
            practical=practical
        )


    # Edit Practical
    @app.route("/practicals/edit/<int:practical_id>", methods=["GET", "POST"])
    @login_required
    def edit_practical(practical_id):

        db = get_db()

        practical = db.execute(
            """
            SELECT p.*
            FROM practicals p
            JOIN subjects s ON p.subject_id = s.id
            WHERE p.id = ? AND s.user_id = ?
            """,
            (practical_id, session["user_id"])
        ).fetchone()

        if practical is None:
            flash("Practical not found.", "danger")
            return redirect(url_for("practicals"))

        subjects = db.execute(
            """
            SELECT id, name
            FROM subjects
            WHERE user_id = ?
            ORDER BY name
            """,
            (session["user_id"],)
        ).fetchall()

        if request.method == "POST":

            subject_id = request.form.get("subject_id", "")
            title = request.form.get("title", "").strip()
            objective = request.form.get("objective", "").strip()
            theory = request.form.get("theory", "").strip()
            procedure = request.form.get("procedure", "").strip()
            observations = request.form.get("observations", "").strip()
            result = request.form.get("result", "").strip()

            error = None

            if not subject_id or not title:
                error = "Subject and practical title are required."

            elif len(title) > 150:
                error = "Practical title is too long."

            if error is None:

                subject = db.execute(
                    """
                    SELECT id
                    FROM subjects
                    WHERE id = ? AND user_id = ?
                    """,
                    (subject_id, session["user_id"])
                ).fetchone()

                if subject is None:
                    error = "Please select a valid subject."

            if error is None:

                db.execute(
                    """
                    UPDATE practicals
                    SET subject_id = ?,
                        title = ?,
                        objective = ?,
                        theory = ?,
                        procedure = ?,
                        observations = ?,
                        result = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (
                        subject_id,
                        title,
                        objective,
                        theory,
                        procedure,
                        observations,
                        result,
                        practical_id
                    )
                )

                db.commit()

                flash("Practical updated successfully!", "success")

                return redirect(
                    url_for(
                        "practical_detail",
                        practical_id=practical_id
                    )
                )

            flash(error, "danger")

        user = db.execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        return render_template(
            "edit_practical.html",
            user=user,
            practical=practical,
            subjects=subjects
        )


    # Delete Practical
    @app.route("/practicals/delete/<int:practical_id>", methods=["POST"])
    @login_required
    def delete_practical(practical_id):

        db = get_db()

        practical = db.execute(
            """
            SELECT p.id
            FROM practicals p
            JOIN subjects s ON p.subject_id = s.id
            WHERE p.id = ? AND s.user_id = ?
            """,
            (practical_id, session["user_id"])
        ).fetchone()

        if practical is None:
            flash("Practical not found.", "danger")

        else:

            db.execute(
                """
                DELETE FROM practicals
                WHERE id = ?
                """,
                (practical_id,)
            )

            db.commit()

            flash("Practical deleted successfully!", "success")

        return redirect(url_for("practicals"))


    # Change Practical Status
    @app.route("/practicals/status/<int:practical_id>", methods=["POST"])
    @login_required
    def change_practical_status(practical_id):

        db = get_db()

        practical = db.execute(
            """
            SELECT p.id, p.status
            FROM practicals p
            JOIN subjects s ON p.subject_id = s.id
            WHERE p.id = ? AND s.user_id = ?
            """,
            (practical_id, session["user_id"])
        ).fetchone()

        if practical is None:
            flash("Practical not found.", "danger")

        else:

            if practical["status"] == "pending":
                new_status = "completed"
            else:
                new_status = "pending"

            db.execute(
                """
                UPDATE practicals
                SET status = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (new_status, practical_id)
            )

            db.commit()

            flash("Practical status updated!", "success")

        return redirect(
            url_for(
                "practical_detail",
                practical_id=practical_id
            )
        )


    # Viva Questions
    @app.route("/viva")
    @login_required
    def viva():

        db = get_db()

        user = db.execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        practicals = db.execute(
            """
            SELECT
                p.id,
                p.title,
                s.name AS subject_name
            FROM practicals p
            JOIN subjects s ON p.subject_id = s.id
            WHERE s.user_id = ?
            ORDER BY p.created_at DESC
            """,
            (session["user_id"],)
        ).fetchall()

        questions = db.execute(
            """
            SELECT
                v.id,
                v.question,
                v.answer,
                p.title AS practical_title,
                p.id AS practical_id,
                s.name AS subject_name
            FROM viva_questions v
            JOIN practicals p ON v.practical_id = p.id
            JOIN subjects s ON p.subject_id = s.id
            WHERE s.user_id = ?
            ORDER BY v.created_at DESC
            """,
            (session["user_id"],)
        ).fetchall()

        return render_template(
            "viva.html",
            user=user,
            practicals=practicals,
            questions=questions
        )


    # Add Viva Question
    @app.route("/viva/add/<int:practical_id>", methods=["GET", "POST"])
    @login_required
    def add_viva_question(practical_id):

        db = get_db()

        practical = db.execute(
            """
            SELECT p.id, p.title
            FROM practicals p
            JOIN subjects s ON p.subject_id = s.id
            WHERE p.id = ? AND s.user_id = ?
            """,
            (practical_id, session["user_id"])
        ).fetchone()

        if practical is None:
            flash("Practical not found.", "danger")
            return redirect(url_for("viva"))

        if request.method == "POST":

            question = request.form.get("question", "").strip()
            answer = request.form.get("answer", "").strip()

            if not question:
                flash("Question is required.", "danger")

            else:

                db.execute(
                    """
                    INSERT INTO viva_questions
                    (practical_id, question, answer)
                    VALUES (?, ?, ?)
                    """,
                    (practical_id, question, answer)
                )

                db.commit()

                flash("Viva question added successfully!", "success")

                return redirect(url_for("viva"))

        user = db.execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        return render_template(
            "add_viva.html",
            user=user,
            practical=practical
        )


    # Edit Viva Question
    @app.route("/viva/edit/<int:question_id>", methods=["GET", "POST"])
    @login_required
    def edit_viva_question(question_id):

        db = get_db()

        question = db.execute(
            """
            SELECT v.*
            FROM viva_questions v
            JOIN practicals p ON v.practical_id = p.id
            JOIN subjects s ON p.subject_id = s.id
            WHERE v.id = ? AND s.user_id = ?
            """,
            (question_id, session["user_id"])
        ).fetchone()

        if question is None:
            flash("Viva question not found.", "danger")
            return redirect(url_for("viva"))

        if request.method == "POST":

            question_text = request.form.get("question", "").strip()
            answer = request.form.get("answer", "").strip()

            if not question_text:
                flash("Question is required.", "danger")

            else:

                db.execute(
                    """
                    UPDATE viva_questions
                    SET question = ?,
                        answer = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (question_text, answer, question_id)
                )

                db.commit()

                flash("Viva question updated successfully!", "success")

                return redirect(url_for("viva"))

        user = db.execute(
            """
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        return render_template(
            "edit_viva.html",
            user=user,
            question=question
        )


    # Delete Viva Question
    @app.route("/viva/delete/<int:question_id>", methods=["POST"])
    @login_required
    def delete_viva_question(question_id):

        db = get_db()

        question = db.execute(
            """
            SELECT v.id
            FROM viva_questions v
            JOIN practicals p ON v.practical_id = p.id
            JOIN subjects s ON p.subject_id = s.id
            WHERE v.id = ? AND s.user_id = ?
            """,
            (question_id, session["user_id"])
        ).fetchone()

        if question is None:
            flash("Viva question not found.", "danger")

        else:


            db.execute(
                """
                DELETE FROM viva_questions
                WHERE id = ?
                """,
                (question_id,)
            )

            db.commit()


            db.commit()

            flash("Viva question deleted successfully!", "success")

        return redirect(url_for("viva"))



    # Logout
    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():

        session.clear()

        flash("You have been logged out.", "success")

        return redirect(url_for("login"))

    # Health check
    @app.route("/health")
    def health():

        return jsonify({
            "application": "PracPilot",
            "status": "healthy"
        }), 200

    return app


app = create_app()


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=app.config["DEBUG"]
    )
