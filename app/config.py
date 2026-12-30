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

    # Return error details to the browser
    SHOW_DEBUG_ERRORS = os.getenv("SHOW_DEBUG_ERRORS", "false").lower() == "true"

    # Pick up template edits without a restart
    TEMPLATES_AUTO_RELOAD = True
