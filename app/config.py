import os


class Config:

    SECRET_KEY = os.getenv("SECRET_KEY", "change-me")

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://"
        f"{os.getenv('MYSQL_USER')}:{os.getenv('MYSQL_PASSWORD')}"
        f"@mariadb:3306/"
        f"{os.getenv('MYSQL_DATABASE')}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ------------------------------------------------------------------
    # INTENTIONALLY VULNERABLE (when enabled): Verbose Error Disclosure
    # ------------------------------------------------------------------
    # When SHOW_DEBUG_ERRORS=true, Flask's DEBUG mode is activated.
    # Unhandled exceptions then display Flask's full interactive debugger,
    # which includes:
    #   - Full Python stack traces with source file paths and line numbers
    #   - Variable values and local scope at each frame
    #   - An interactive Python console (arbitrary code execution if
    #     reachable by an attacker -- even in a "staging" environment)
    #
    # Leaving debug mode enabled in any deployed environment is a critical
    # misconfiguration. The interactive debugger is protected by a PIN in
    # Werkzeug, but that PIN can be derived from filesystem metadata on
    # some platforms.
    #
    # This flag defaults to False. To demonstrate the anti-pattern in the
    # lab: set SHOW_DEBUG_ERRORS=true in .env.example and restart.
    #
    # A later lab should confirm this is always False in production by:
    #   assert not app.debug, "DEBUG must be False in production"
    # ------------------------------------------------------------------
    SHOW_DEBUG_ERRORS = os.getenv("SHOW_DEBUG_ERRORS", "false").lower() == "true"

    # Enable Flask debug mode only when explicitly requested
    DEBUG = SHOW_DEBUG_ERRORS