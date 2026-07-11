# NAS 배포 가이드 (Synology DSM / Docker)

`auto_blog`를 시놀로지 NAS 등 Docker 지원 NAS에 상시 실행하는 방법입니다.

## 요구 사항

- DSM 7.0+ **Container Manager** (또는 Docker 패키지)
- Git 또는 SSH로 프로젝트 복사 가능
- 외부에서 접속할 경우 라우터 포트포워딩 (선택)

## 1. 프로젝트 받기

### 방법 A — NAS SSH (권장)

```bash
ssh admin@NAS_IP
sudo mkdir -p /volume1/docker
cd /volume1/docker
git clone https://github.com/Mansejin/auto_blog.git
cd auto_blog
```

### 방법 B — PC에서 clone 후 NAS 공유폴더로 복사

`docker` 공유폴더에 `auto_blog` 폴더 전체를 넣습니다.

## 2. 환경 변수 (.env)

```bash
cp .env.example .env
nano .env   # 또는 시놀로지 텍스트 에디터
```

**필수 설정:**

```env
GEMINI_API_KEY=AIza...실제키...
GEMINI_MODEL=gemini-2.5-flash
APP_ENV=production
APP_SECRET_KEY=랜덤-긴-문자열

# NAS IP로 접속할 때 (예: 192.168.0.10)
CORS_ORIGINS=http://192.168.0.10:8000,http://localhost:8000

# 외부 포트를 바꿀 때만
APP_PUBLISH_PORT=8000
```

## 3. 데이터 폴더 권한

컨테이너는 UID `1000` 사용자로 실행됩니다.

```bash
mkdir -p data/images
sudo chown -R 1000:1000 data
```

권한 오류가 나면 (이미지 업로드/DB 저장 실패):

```bash
sudo chmod -R 775 data
# 또는 Container Manager에서 볼륨 경로를 NAS admin이 쓰기 가능한 폴더로 지정
```

## 4. 빌드 & 실행

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f auto_blog
```

정상 시:

- `http://NAS_IP:8000/` — 웹 UI
- `http://NAS_IP:8000/api/health` — 헬스체크

## 5. Synology Container Manager (GUI)

1. **프로젝트** → **생성** → `docker-compose.yml` 있는 폴더 선택  
   (`/volume1/docker/auto_blog`)
2. 프로젝트 이름: `auto_blog`
3. **빌드** 후 **실행**
4. **컨테이너** → `auto_blog` → **세부정보** → 포트 `8000` 확인
5. **볼륨** 탭에서 `./data` → `/app/data` 매핑 확인

`.env`는 프로젝트 루트에 두면 compose가 자동 로드합니다.

## 6. 업데이트

```bash
cd /volume1/docker/auto_blog
git pull origin main
docker compose up -d --build
```

`data/` 폴더는 유지되므로 DB·업로드 이미지는 그대로입니다.

## 7. 역방향 프록시 (선택)

DSM **제어판 → 로그인 포털 → 고급 → 역방향 프록시** 에서:

| 항목 | 값 |
|------|-----|
| 소스 | `https://blog.내도메인.com` |
| 대상 | `http://localhost:8000` |

HTTPS 적용 후 `.env`의 `CORS_ORIGINS`에 `https://blog.내도메인.com` 추가.

## 8. 자주 나는 문제

| 증상 | 해결 |
|------|------|
| `Permission denied` on data | `chown -R 1000:1000 data` |
| 원고 생성 실패 | `.env`의 `GEMINI_API_KEY` 확인 후 `docker compose restart` |
| 포트 접속 안 됨 | DSM 방화벽에서 8000 허용, 포트포워딩 확인 |
| 빌드 느림 | NAS CPU 제한 — 첫 빌드 5~15분 걸릴 수 있음 |

## 9. 백업

주기적으로 NAS 백업 대상에 포함:

```
/volume1/docker/auto_blog/data/
```

- `auto_blog.db` — 리뷰 잡·초안
- `images/` — 업로드 사진
