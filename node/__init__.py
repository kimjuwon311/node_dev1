import os
from flask import Flask
from .extensions import db, migrate, csrf

def create_app():
    app = Flask(__name__)

    # config 로드 (네 프로젝트 방식에 맞게)
    app.config.from_object('config')

    # ---- Security defaults (prod에서 환경변수로 제어 권장) ----
    # SECRET_KEY 는 config.py에서 환경변수 기반으로 설정됨
    app.config.setdefault("SESSION_COOKIE_HTTPONLY", True)
    app.config.setdefault("SESSION_COOKIE_SAMESITE", "Lax")
    # HTTPS 배포 시 True 권장 (개발 중엔 False 가능)
    app.config.setdefault("SESSION_COOKIE_SECURE", os.getenv("SESSION_COOKIE_SECURE", "0") == "1")

    # init extensions
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    # template globals
    from .forms import EmailRequestForm
    @app.context_processor
    def inject_auth_forms():
        return {"auth_email_form": EmailRequestForm()}

    # blueprint import/register
    from .views import main, post, auth, comment, public, profile, explore, keyword, tags_api, search_api
    app.register_blueprint(main.bp)
    app.register_blueprint(post.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(comment.bp)
    app.register_blueprint(public.bp)
    app.register_blueprint(profile.bp)
    app.register_blueprint(explore.bp)
    app.register_blueprint(keyword.bp)
    app.register_blueprint(tags_api.bp)
    app.register_blueprint(search_api.bp)

    return app
