import os


class Config:
    """Central configuration settings for PracPilot."""

    SECRET_KEY = os.environ.get("SECRET_KEY")

    if not SECRET_KEY:
      raise RuntimeError("SECRET_KEY environment variable is not set.")

    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"

    DATABASE_URL = os.environ.get("DATABASE_URL")
    
    # Session security
    PERMANENT_SESSION_LIFETIME = 3600
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = (
        os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    )

    # SQLite database location
    DATABASE = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "instance",
        "pracpilot.db"
    )
