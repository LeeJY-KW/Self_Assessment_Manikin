# 오라클 클라우드 무료 서버 배포 (Cloudflare Tunnel)

Oracle Cloud Free Tier VM(Ubuntu)에 nginx + gunicorn + MySQL로 올리고,
**Cloudflare Tunnel**로 외부에 공개하는 순서입니다.

```
방문자 ─HTTPS─▶ Cloudflare ─터널─▶ cloudflared ─▶ nginx 127.0.0.1:8080 ─┬─ /static/ (영상·이미지) 직접 전송
                                    (서버 안)                             └─ 나머지 ─▶ gunicorn 127.0.0.1:8000 ─▶ Flask ─▶ MySQL
```

- 서버가 Cloudflare 쪽으로 연결을 거는 방식이라 **오라클 보안 목록·iptables에 웹 포트를 열지 않습니다.** (SSH 22번만 열림)
- HTTPS 인증서는 Cloudflare가 처리합니다.
- 한 서버에 앱을 여러 개 둘 때는 앱마다 내부 포트(8080, 8081 …)를 정하고, 터널에 주소(`sam.도메인`, `app2.도메인` …)만 추가하면 됩니다.

| 파일 | 위치 |
|---|---|
| `sam.env.example` | `/etc/sam/sam.env` (비밀 값) |
| `sam.service` | `/etc/systemd/system/sam.service` |
| `nginx-sam.conf` | `/etc/nginx/sites-available/sam` (SAM만 도메인 전체에 올릴 때) |
| `nginx-multi.conf` | `/etc/nginx/sites-available/jun-server` (도메인 하나에 여러 앱을 경로로 나눌 때, 아래 9단계) |
| `schema.sql` | MySQL 테이블 생성 |
| `../security.example/` | 앱 폴더 안의 `security/`로 복사 |
| `../scripts/import_videos.py` | 영상 폴더를 DB에 등록 |

## 1. 인스턴스 만들기

- 이미지: **Canonical Ubuntu 24.04** (Python 3.12 기본 포함)
- 모양: `VM.Standard.A1.Flex` (Ampere, 무료 한도 4 OCPU · 24GB)
- 네트워크: 새 VCN + public subnet, **공인 IPv4 자동 할당 켜기** (SSH 접속용)
- SSH 키: 공개 키(`.pub`) 업로드
- 부트 볼륨: 영상(약 7.6GB)과 다른 앱까지 고려해 넉넉히 (무료 한도 총 200GB)

웹 포트(80·443)는 **열지 않아도 됩니다.**

접속:

```bash
ssh -i ~/.ssh/oracle_sam ubuntu@서버IP
```

## 2. 패키지 설치

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git python3-venv nginx mysql-server
sudo timedatectl set-timezone Asia/Seoul
```

## 3. 앱 받기

```bash
cd ~
git clone https://github.com/LeeJY-KW/Self_Assessment_Manikin.git
cd Self_Assessment_Manikin
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp -r security.example security
```

`security/`는 git에 올라가지 않습니다. 비밀 값은 `security/config.py`가 아니라 `/etc/sam/sam.env`에 넣습니다.

## 4. MySQL

DB 비밀번호를 하나 정합니다 (5단계에서 같은 값을 씁니다).

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(24))"   # DB 비밀번호로 쓸 값
sudo mysql <<'SQL'
CREATE DATABASE sam CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'sam'@'localhost' IDENTIFIED BY '여기에-DB-비밀번호';
GRANT ALL PRIVILEGES ON sam.* TO 'sam'@'localhost';
SQL
sudo mysql sam < deploy/schema.sql
```

**기존 NAS 서버 데이터를 옮길 때**는 `schema.sql` 대신 덤프를 씁니다.

```bash
# NAS에서
mysqldump -u 사용자 -p --port 3307 DB이름 sam_user sam_movie sam_assessment > sam_dump.sql
# 오라클 서버에서
sudo mysql sam < sam_dump.sql
```

## 5. 환경 변수

```bash
sudo mkdir -p /etc/sam
sudo cp deploy/sam.env.example /etc/sam/sam.env
sudo chmod 600 /etc/sam/sam.env
python3 -c "import secrets; print(secrets.token_urlsafe(48))"   # SAM_SECRET_KEY로 쓸 값
sudo nano /etc/sam/sam.env    # SAM_SECRET_KEY, SAM_DB_PASSWORD, SAM_ADMIN_IDS 채우기
```

`SAM_COOKIE_SECURE=1`은 그대로 둡니다 (터널로 들어오는 방문자는 항상 HTTPS).

## 6. 영상 올리기

영상은 git에 없으므로 따로 복사합니다. 폴더 구조는 `static/Video/<감정>/파일.mp4`입니다.

```powershell
# 내 PC(Windows PowerShell)에서
scp -i $HOME\.ssh\oracle_sam -r "C:\...\static\Video" ubuntu@서버IP:~/Self_Assessment_Manikin/static/
```

올린 뒤 서버에서 DB에 등록합니다. 이미 등록된 이름은 건너뜁니다.

```bash
cd ~/Self_Assessment_Manikin
set -a; source <(sudo cat /etc/sam/sam.env); set +a     # DB 접속 정보 불러오기
.venv/bin/python scripts/import_videos.py --dry-run   # 목록 확인
.venv/bin/python scripts/import_videos.py
```

nginx가 영상 파일을 읽을 수 있어야 합니다.

```bash
chmod o+x /home/ubuntu
chmod -R o+rX ~/Self_Assessment_Manikin/static
```

## 7. 앱 서비스와 nginx

```bash
sudo cp deploy/sam.service /etc/systemd/system/sam.service
sudo systemctl daemon-reload
sudo systemctl enable --now sam
sudo systemctl status sam          # active (running) 확인
journalctl -u sam -f               # 로그 보기 (Ctrl+C로 종료)

sudo cp deploy/nginx-sam.conf /etc/nginx/sites-available/sam
sudo ln -s /etc/nginx/sites-available/sam /etc/nginx/sites-enabled/sam
sudo nginx -t && sudo systemctl reload nginx
```

서버 안에서 응답하는지 확인합니다.

```bash
curl -I http://127.0.0.1:8080/              # HTTP/1.1 200 OK
curl -I http://127.0.0.1:8080/static/css/app.css
```

## 8. cloudflared 설치

```bash
ARCH=$(dpkg --print-architecture)   # A1은 arm64
curl -fL -o /tmp/cloudflared.deb \
  "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-${ARCH}.deb"
sudo dpkg -i /tmp/cloudflared.deb
cloudflared --version
```

### 8-1. 도메인 없이 임시 테스트 (Quick Tunnel)

Cloudflare 계정 없이 임시 주소를 받아 바로 확인할 수 있습니다.

```bash
cloudflared tunnel --url http://127.0.0.1:8080
```

출력에 나오는 `https://….trycloudflare.com` 주소로 접속합니다. **테스트 전용**입니다.
명령을 끄면(Ctrl+C) 주소가 사라지고, 다시 켤 때마다 주소가 바뀝니다.

### 8-2. 도메인 연결 (정식)

1. Cloudflare에서 도메인을 구입합니다 (Cloudflare Registrar로 사면 DNS가 자동으로 Cloudflare에 연결됨).
2. 대시보드 **Zero Trust → Networks → Tunnels → Create a tunnel** → 유형 **Cloudflared** → 이름 입력 (예: `oracle-osaka`).
3. 환경 선택 화면에서 **Debian / arm64**를 고르면 `sudo cloudflared service install <토큰>` 명령이 나옵니다.
   cloudflared는 8단계에서 이미 설치했으므로 **이 `service install` 줄만** 서버에서 실행합니다.
   (토큰은 비밀 값입니다. 다른 곳에 붙여 넣거나 공유하지 마세요.)
4. **Public hostname** 추가:

   | 항목 | 값 |
   |---|---|
   | Subdomain | `sam` |
   | Domain | 구입한 도메인 |
   | Service | `HTTP` · `127.0.0.1:8080` |

5. 저장하면 `https://sam.도메인`으로 접속됩니다.

서버에서 터널 상태 확인:

```bash
sudo systemctl status cloudflared
```

**다른 앱을 추가할 때**: 그 앱을 서버 안의 다른 포트(예: `127.0.0.1:8081`)로 띄우고,
같은 터널에 Public hostname(`app2.도메인` → `HTTP 127.0.0.1:8081`)만 추가하면 됩니다. 포트를 열 필요는 없습니다.

## 9. 도메인 하나에 여러 앱 (경로로 나누기)

서브도메인(`sam.도메인`) 대신 경로로 나눠 올릴 수도 있습니다.

| 주소 | 내용 |
|---|---|
| `https://도메인/` | 이력서 정적 사이트 (`/home/ubuntu/LeeJY-KW.github.io`) |
| `https://도메인/sam-demo/` | SAM (gunicorn 127.0.0.1:8000) |
| `https://도메인/sofi-demo/` | SOFI 데모 (waitress 127.0.0.1:5501). 기기용 API는 막고 데모 화면·분석만 공개 |

SAM은 nginx가 보내는 `X-Forwarded-Prefix: /sam-demo`를 보고 링크를 `/sam-demo/...`로 만듭니다 (`SAM_PROXY_COUNT=1` 필요).

```bash
cd ~ && git clone --depth 1 https://github.com/LeeJY-KW/LeeJY-KW.github.io.git
chmod -R o+rX ~/LeeJY-KW.github.io
sudo cp ~/Self_Assessment_Manikin/deploy/nginx-multi.conf /etc/nginx/sites-available/jun-server
sudo ln -sf /etc/nginx/sites-available/jun-server /etc/nginx/sites-enabled/jun-server
sudo rm -f /etc/nginx/sites-enabled/sam /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

터널에는 Public hostname을 **하나만** 등록합니다.

| 항목 | 값 |
|---|---|
| Subdomain | (비움) |
| Domain | 구입한 도메인 |
| Path | (비움) |
| Service | `HTTP` · `127.0.0.1:8080` |

경로 이름을 바꾸려면 `nginx-multi.conf`의 `/sam-demo`, `/sofi-demo`를 모두 같이 바꾸고 nginx를 reload 합니다.

## 업데이트

```bash
cd ~/Self_Assessment_Manikin
git pull
.venv/bin/pip install -r requirements.txt
sudo systemctl restart sam
```

## 문제 해결

| 증상 | 확인할 것 |
|---|---|
| 도메인 접속 시 Cloudflare 오류 1033 / 502 | `sudo systemctl status cloudflared`, 7단계 `curl`이 200인지, Public hostname의 Service가 `HTTP 127.0.0.1:8080`인지 |
| 7단계 `curl`이 502 | `journalctl -u sam -n 50` — 대부분 `/etc/sam/sam.env` 값 누락이나 DB 접속 실패 |
| 영상만 안 나옴(403/404) | 6단계 권한, `static/Video/<감정>/` 경로와 DB의 `movie_path`가 같은지 |
| 로그인이 바로 풀림 | HTTP(`서버IP:8080`)로 접속하면서 `SAM_COOKIE_SECURE=1`인지. 터널(HTTPS)로 접속하면 1이 맞음 |

## 부록: 도메인 없이 IP:8080으로 임시 공개

도메인을 사기 전에 참가자가 고정 주소로 접속해야 할 때만 씁니다. HTTPS가 아니므로 오래 쓰지 마세요.

1. `/etc/nginx/sites-available/sam`의 `listen 127.0.0.1:8080;`을 `listen 8080;`으로 바꾸고 `sudo systemctl reload nginx`
2. 오라클 콘솔 → 서브넷 보안 목록 → 수신 규칙: `0.0.0.0/0`, TCP `8080`
3. VM 방화벽:

   ```bash
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 8080 -j ACCEPT
   sudo netfilter-persistent save
   ```

4. `/etc/sam/sam.env`의 `SAM_COOKIE_SECURE=0`으로 바꾸고 `sudo systemctl restart sam`

도메인과 터널을 연결한 뒤에는 위 1~4를 되돌립니다 (`listen 127.0.0.1:8080;`, 8080 규칙 삭제, `SAM_COOKIE_SECURE=1`).
