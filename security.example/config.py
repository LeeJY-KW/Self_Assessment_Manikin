"""서버 설정. 이 폴더를 security/로 복사해서 쓴다.

비밀 값은 코드에 적지 않고 환경 변수에서 읽는다.
systemd로 실행하면 /etc/sam/sam.env(deploy/sam.env.example 참고)가 환경 변수로 들어온다.
"""
import os


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"환경 변수 {name}가 필요합니다. /etc/sam/sam.env를 확인하세요.")
    return value


DATABASE = {
    "HOST": os.environ.get("SAM_DB_HOST", "127.0.0.1"),
    "PORT": int(os.environ.get("SAM_DB_PORT", "3306")),
    "USER": os.environ.get("SAM_DB_USER", "sam"),
    "PASSWORD": _required("SAM_DB_PASSWORD"),
    "DATABASE": os.environ.get("SAM_DB_NAME", "sam"),
}

SESSION_SECRET_KEY = _required("SAM_SECRET_KEY")

# 관리자 화면(CSV 내보내기 · 비밀번호 재설정)을 쓸 수 있는 아이디. 쉼표로 구분.
ADMIN_IDS = [v.strip() for v in os.environ.get("SAM_ADMIN_IDS", "").split(",") if v.strip()]

# 몇 개 평가할 때마다 휴식 화면을 띄울지 (0이면 끔)
REST_EVERY = int(os.environ.get("SAM_REST_EVERY", "12"))
