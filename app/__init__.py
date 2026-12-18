# -*- coding: utf-8 -*-
"""Flask 应用工厂。"""
from flask import Flask

from . import config, db


def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["SESSION_COOKIE_HTTPONLY"] = config.SESSION_COOKIE_HTTPONLY
    app.config["SESSION_COOKIE_SAMESITE"] = config.SESSION_COOKIE_SAMESITE
    app.config["PERMANENT_SESSION_LIFETIME"] = config.PERMANENT_SESSION_LIFETIME

    db.init_db()
    from .data.seed import seed_all
    seed_all()

    from . import routes
    app.register_blueprint(routes.bp)

    from .filters import register_filters
    register_filters(app)

    return app
