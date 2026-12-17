"""SAM(Self-Assessment Manikin) 영상 감정 평가 웹 앱."""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import List

from flask import Flask, render_template

ROOT = Path(__file__).resolve().parents[1]
# security/ 안의 모듈끼리 `import config`처럼 서로 불러도 되도록 경로를 잡아 둔다.
sys.path.insert(0, str(ROOT / "security"))
sys.path.insert(0, str(ROOT))


def _env_list(name: str) -> List[str]:
    return [v.strip() for v in os.environ.get(name, "").split(",") if v.strip()]


def create_app() -> Flask:
    from security import config

    app = Flask(__name__, template_folder=str(ROOT / "templates"),
                static_folder=str(ROOT / "static"))

    secret = os.environ.get("SAM_SECRET_KEY") or getattr(config, "SESSION_SECRET_KEY", None)
    if not secret:
        raise RuntimeError("SESSION_SECRET_KEY(security/config.py) 또는 SAM_SECRET_KEY 환경 변수가 필요합니다.")

    app.config.update(
        SECRET_KEY=secret,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SAM_COOKIE_SECURE") == "1",
        # 몇 개 평가할 때마다 휴식 화면을 띄울지 (0이면 끔)
        REST_EVERY=int(os.environ.get("SAM_REST_EVERY", getattr(config, "REST_EVERY", 12))),
        # CSV 내보내기를 쓸 수 있는 관리자 아이디
        ADMIN_IDS=set(_env_list("SAM_ADMIN_IDS")) or set(getattr(config, "ADMIN_IDS", ())),
    )

    # nginx 같은 리버스 프록시 뒤에서 실행할 때: 프록시가 넘겨 준 HTTPS·주소 정보를 믿는다
    proxy_count = int(os.environ.get("SAM_PROXY_COUNT", "0"))
    if proxy_count:
        from werkzeug.middleware.proxy_fix import ProxyFix
        # x_prefix: nginx가 X-Forwarded-Prefix(예: /sam-demo)를 보내면 그 경로 아래에서 동작
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxy_count, x_proto=proxy_count,
                                x_host=proxy_count, x_prefix=proxy_count)

    from .views import admin, auth, survey
    from .web import csrf_token, inject_globals, protect_csrf

    app.before_request(protect_csrf)
    app.context_processor(inject_globals)
    app.jinja_env.globals["csrf_token"] = csrf_token  # import한 매크로에서도 쓰도록 전역 등록
    app.register_blueprint(auth.bp)
    app.register_blueprint(survey.bp)
    app.register_blueprint(admin.bp)

    errors = {
        400: ("요청을 처리하지 못했어요", "페이지를 새로고침한 뒤 다시 시도해 주세요."),
        403: ("접근 권한이 없어요", "관리자 계정으로 로그인해 주세요."),
        404: ("페이지를 찾을 수 없어요", "주소를 다시 확인해 주세요."),
        500: ("문제가 생겼어요", "잠시 후 다시 시도해 주세요. 계속되면 연구 담당자에게 알려 주세요."),
    }

    def make_handler(code):
        def handler(_):
            title, message = errors[code]
            return render_template("error.html", title=title, message=message), code
        return handler

    for code in errors:
        app.register_error_handler(code, make_handler(code))

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    return app
