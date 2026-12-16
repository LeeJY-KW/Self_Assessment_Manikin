"""개발·서버 실행 진입점.

    python app.py                      # 기본 0.0.0.0:50550
    SAM_PORT=5000 python app.py

운영 서버는 gunicorn으로 실행한다 (deploy/README.md 참고).
"""
import os

from sam import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host=os.environ.get("SAM_HOST", "0.0.0.0"),
            port=int(os.environ.get("SAM_PORT", 50550)),
            debug=os.environ.get("SAM_DEBUG") == "1")
