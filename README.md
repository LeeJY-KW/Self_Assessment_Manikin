# Self Assessment Manikin

영상 자극을 보고 SAM(Self-Assessment Manikin) 척도로 감정을 평가하는 Flask 웹 앱입니다.
참가자는 회원가입·로그인 후 영상을 한 개씩 끝까지 보고, 영상마다 6개 문항에 답합니다.

| 문항 | 척도 |
|---|---|
| Valence · Arousal · Dominance | 9점 (SAM 그림 5장) |
| Liking | 9점 |
| Familiarity | 5점 |
| Emotion | 즐거움 · 흥분 · 잔잔함 · 슬픔 · 두려움 · 화남 |

- 영상이 끝나야 문항이 열리고, 영상을 앞으로 건너뛸 수 없습니다.
- 빠진 문항이 있으면 제출 전에 표시해 주고, 서버에서도 값의 범위를 다시 검사합니다.
- 일정 개수(기본 12개)마다 휴식 화면이 나옵니다.
- 새로고침하거나 중간에 나갔다 와도 보던 영상과 진행 상황이 유지됩니다.
- 관리자 계정은 `/admin`에서 전체 평가 결과를 CSV로 내려받을 수 있습니다.

## 구조

```
app.py                 실행 진입점
sam/
  __init__.py          앱 생성, 설정, 오류 페이지
  scales.py            평가 문항·척도·이미지 정의 (문항을 바꾸려면 여기만 수정)
  web.py               CSRF 보호, 로그인·관리자 확인
  views/auth.py        로그인 · 회원가입 · 로그아웃
  views/survey.py      홈 → 안내 → 영상 평가 → 휴식 → 완료
  views/admin.py       관리자 화면, CSV 내보내기, 비밀번호 재설정
model/UserDAO.py       MySQL 접근
security/              (git 제외) 설정 · SQL · 비밀번호 해시 · 회원 저장 모듈
security.example/      security/ 예시 (cp -r security.example security)
scripts/import_videos.py  static/Video/<감정>/ 영상을 DB에 등록
deploy/                오라클 클라우드 + Cloudflare Tunnel 배포 설정 (nginx · systemd · DB 스키마 · 안내서)
templates/             Jinja 템플릿
static/css/app.css     스타일 (외부 CSS 라이브러리 없음)
static/js/survey.js    영상 시청 확인, 빠진 문항 안내
static/img/            SAM 그림·감정 아이콘
static/Video/          (git 제외) 평가용 영상
```

## 주소

| 주소 | 내용 |
|---|---|
| `/` | 홈 (진행률, 시작·이어하기) |
| `/signin`, `/signup`, `/logout` | 로그인 · 회원가입 · 로그아웃 |
| `/samtest` | 평가 안내 |
| `/samtest/trial` | 영상 평가 |
| `/samtest/rest`, `/samtest/done` | 휴식 · 완료 |
| `/admin/`, `/admin/export.csv` | 관리자 화면 · CSV 내려받기 · 참가자 비밀번호 재설정 |

## 실행

1. 패키지 설치 (서버 기준 Python 3.8, Flask 3.0.3)

   ```bash
   pip install -r requirements.txt
   ```

2. `security/` 폴더 준비 (저장소에 포함되지 않음)

   `cp -r security.example security`로 시작하면 됩니다. 예시의 `config.py`는 비밀 값을 환경 변수(`SAM_DB_PASSWORD`, `SAM_SECRET_KEY` 등, `deploy/sam.env.example` 참고)에서 읽습니다.

   | 파일 | 내용 |
   |---|---|
   | `config.py` | `SESSION_SECRET_KEY`, `DATABASE = {HOST, PORT, USER, PASSWORD, DATABASE}` |
   | `sql.py` | `UserDAO`가 쓰는 SQL 문을 돌려주는 함수들 (아래 참고) |
   | `password_hash.py` | `PasswordHash().password_hash(비밀번호)` |
   | `usertemp.py` | `UserTemp().setup(아이디, 비밀번호해시, 이메일, 이름, 생년월일, 전화번호, 성별)` 후 `saveuser()` |

   `config.py`에 선택적으로 다음 값을 둘 수 있습니다.

   ```python
   ADMIN_IDS = ["admin_id"]   # 관리자 화면(CSV · 비밀번호 재설정)을 쓸 수 있는 아이디
   REST_EVERY = 12            # 몇 개마다 휴식 화면을 띄울지 (0이면 끔)
   ```

3. DB 테이블을 만들고(`deploy/schema.sql`), 영상을 `static/Video/<감정>/`에 넣은 뒤 `python scripts/import_videos.py`로 `sam_movie`에 등록합니다.

4. 서버 실행

   ```bash
   python app.py              # http://localhost:50550
   ```

### `security/sql.py` 함수

| 함수 | 인자 | 용도 |
|---|---|---|
| `signin_sql()` | 아이디 | 비밀번호 해시 1열 조회 |
| `signup_sql()` | 아이디, 비밀번호, 이메일, 이름, 생년월일, 전화번호, 0, 성별 | 회원 저장 |
| `check_id_sql()` | 아이디 | 아이디 중복 확인 |
| `check_email_sql()` | 이메일 | 이메일 중복 확인 |
| `change_pwd_sql()` | 비밀번호 해시, 아이디 | 관리자 비밀번호 재설정 |
| `get_movie_sql()` | – | 전체 영상 (이름, 경로, 감정) |
| `get_user_success_movie_sql()` | 아이디 | 참가자가 평가한 (영상 이름, 평가ID). 평가ID는 `아이디/번호`이고 다음 번호는 최대값 + 1 |
| `save_movie_assessment_sql()` | 평가ID, 아이디, 영상이름, valence, arousal, dominance, liking, familiarity, emotion, 0, 재생 시작, 재생 종료 | 평가 저장. 시각은 브라우저 기준 Unix ms |
| `export_assessment_sql()` *(선택)* | – | CSV로 내보낼 SELECT 문. 열 이름이 CSV 머리글이 됨. 예: `SELECT * FROM sam_assessment ORDER BY assessment_user, assessment_id` |

### 환경 변수 (선택)

| 이름 | 기본값 | 설명 |
|---|---|---|
| `SAM_HOST`, `SAM_PORT` | `0.0.0.0`, `50550` | 서버 주소 |
| `SAM_SECRET_KEY` | `config.SESSION_SECRET_KEY` | 세션 서명 키 |
| `SAM_ADMIN_IDS` | `config.ADMIN_IDS` | 쉼표로 구분한 관리자 아이디 |
| `SAM_REST_EVERY` | `config.REST_EVERY` 또는 12 | 휴식 간격 |
| `SAM_COOKIE_SECURE` | – | HTTPS로 서비스할 때 `1` |
| `SAM_PROXY_COUNT` | `0` | nginx 같은 리버스 프록시 뒤에서 실행할 때 `1` |
| `SAM_DEBUG` | – | 개발 중 디버그 모드 `1` |

운영 서버(오라클 클라우드 무료 VM: nginx + gunicorn + MySQL, 외부 공개는 Cloudflare Tunnel) 배포 방법은 [deploy/README.md](deploy/README.md)에 있습니다.
