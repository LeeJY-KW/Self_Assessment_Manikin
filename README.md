# Self Assessment Manikin

영상 자극을 보고 SAM(Self-Assessment Manikin) 척도로 감정을 평가하는 Flask 웹 앱입니다.
참가자는 회원가입·로그인 후 영상 108개를 차례로 보고, 영상마다 다음 항목을 응답합니다.

- Valence, Arousal, Dominance (각 5단계 SAM 그림)
- Liking, Familiarity (각 5단계)
- 감정 범주 (Joy, Excited, Calm, Sad, Fearful, Angry)

응답은 MySQL에 저장되며, 이미 평가한 영상은 건너뛰고 이어서 진행됩니다.

## 구조

```
app.py                 Flask 라우트 (/, /signin, /signup, /samtest, /logout)
model/UserDAO.py       MySQL 접근 (로그인, 회원 확인, 영상 목록, 평가 저장)
security/              (git 제외) 설정·SQL·비밀번호 해시 모듈
templates/html/        Jinja 템플릿 (SB Admin 2 기반)
static/
  css/                 SB Admin 2 스타일, Font Awesome 6, SAM 라디오 버튼 스타일
  img/                 SAM 척도·감정 아이콘 (SVG)
  js/                  SB Admin 2 스크립트
  vendor/              jQuery, jQuery Easing, Bootstrap 4
  webfonts/            Font Awesome 웹폰트
  Video/               (git 제외) 평가용 영상
```

## 실행

1. 패키지 설치

   ```bash
   pip install -r requirements.txt
   ```

2. `security/` 폴더 준비 (저장소에 포함되지 않음)

   | 파일 | 내용 |
   |---|---|
   | `config.py` | `SESSION_SECRET_KEY`, `DATABASE = {HOST, USER, PASSWORD, DATABASE}` |
   | `sql.py` | `UserDAO`가 쓰는 SQL 문을 반환하는 함수들 |
   | `password_hash.py` | `PasswordHash.password_hash()` |
   | `usertemp.py` | 회원가입 정보를 임시 보관·저장하는 `UserTemp` |

3. 평가용 영상을 `static/Video/`에 넣고 DB에 경로를 등록합니다.

4. 서버 실행

   ```bash
   python app.py   # http://localhost:5000
   ```
