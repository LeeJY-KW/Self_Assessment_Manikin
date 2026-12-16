# 오라클 클라우드 무료 서버 배포

Oracle Cloud Free Tier VM(Ubuntu)에 nginx + gunicorn + MySQL로 올리는 순서입니다.

```
브라우저 ─▶ nginx :80/:443 ─┬─ /static/ (영상·이미지)  직접 전송
                             └─ 나머지 ─▶ gunicorn 127.0.0.1:8000 ─▶ Flask 앱 ─▶ MySQL (같은 VM)
```

| 파일 | 위치 |
|---|---|
| `sam.env.example` | `/etc/sam/sam.env` (비밀 값) |
| `sam.service` | `/etc/systemd/system/sam.service` |
| `nginx-sam.conf` | `/etc/nginx/sites-available/sam` |
| `schema.sql` | MySQL 테이블 생성 |
| `../security.example/` | 앱 폴더 안의 `security/`로 복사 |
| `../scripts/import_videos.py` | 영상 폴더를 DB에 등록 |

## 1. 인스턴스 만들기

- 이미지: **Ubuntu 24.04** (Python 3.12 기본 포함)
- 모양: `VM.Standard.A1.Flex`(Ampere, 무료 한도 4 OCPU · 24GB) 또는 `VM.Standard.E2.1.Micro`
  - Micro(1GB 메모리)는 MySQL까지 돌리기 빠듯합니다. 가능하면 A1을 쓰고, Micro라면 `sam.service`의 `--workers`를 2로 줄이세요.
- 부트 볼륨: 영상 용량(현재 약 7.6GB)을 넉넉히 담도록 50GB 이상 (무료 한도 총 200GB)
- SSH 키를 내려받아 둡니다.

**포트 열기 (두 군데 모두 필요)**

1. 콘솔 → 네트워킹 → VCN → 서브넷의 보안 목록 → 수신 규칙 추가: `0.0.0.0/0`, TCP `80`, `443`
2. VM 안의 방화벽 (오라클 우분투 이미지는 기본으로 22번만 열려 있음)

   ```bash
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
   sudo netfilter-persistent save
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

```bash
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

## 6. 영상 올리기

영상은 git에 없으므로 따로 복사합니다. 폴더 구조는 `static/Video/<감정>/파일.mp4`입니다.

```bash
# 내 PC에서 (경로는 실제 값으로)
scp -i 키파일 -r "Video" ubuntu@서버IP:~/Self_Assessment_Manikin/static/
```

용량이 커서 끊기면 `rsync -avP -e "ssh -i 키파일" Video/ ubuntu@서버IP:~/Self_Assessment_Manikin/static/Video/`로 이어 받을 수 있습니다.

올린 뒤 DB에 등록합니다. 이미 등록된 이름은 건너뜁니다.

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

## 7. 서비스 등록

```bash
sudo cp deploy/sam.service /etc/systemd/system/sam.service
sudo systemctl daemon-reload
sudo systemctl enable --now sam
sudo systemctl status sam          # active (running) 확인
journalctl -u sam -f               # 로그 보기

sudo cp deploy/nginx-sam.conf /etc/nginx/sites-available/sam
sudo ln -s /etc/nginx/sites-available/sam /etc/nginx/sites-enabled/sam
sudo rm /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

이제 `http://서버IP`로 접속됩니다.

## 8. HTTPS (도메인이 있을 때)

도메인의 A 레코드를 서버 IP로 지정한 뒤:

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d sam.example.com
```

그다음 `/etc/sam/sam.env`에서 `SAM_COOKIE_SECURE=1`로 바꾸고 `sudo systemctl restart sam`.
도메인이 없다면 무료 DDNS(예: DuckDNS)로 주소를 받아 같은 방법으로 쓸 수 있습니다.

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
| 접속이 안 됨 | 보안 목록 수신 규칙, VM iptables(1단계), `sudo systemctl status nginx` |
| 502 Bad Gateway | `journalctl -u sam -n 50` — 대부분 `/etc/sam/sam.env` 값 누락이나 DB 접속 실패 |
| 영상만 안 나옴(403/404) | 6단계 권한, `static/Video/<감정>/` 경로와 DB의 `movie_path`가 같은지 |
| 로그인이 바로 풀림 | HTTP로 접속하는데 `SAM_COOKIE_SECURE=1`로 되어 있지 않은지 |
