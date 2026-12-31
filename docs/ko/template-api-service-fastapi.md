# FastAPI + CUBRID API 서비스 템플릿

> 🌐 [templates/api-service-fastapi/README.md](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/templates/api-service-fastapi/README.md)의 한국어 안내서입니다. 영어 원문이 표준이며, 명령과 구성은 원문과 같습니다.

## 개요

FastAPI, SQLAlchemy 2.0, CUBRID 11.2로 REST API를 구축하기 위한 프로덕션용 스타터 템플릿입니다.
동기식 SQLAlchemy 세션 수명 주기, 깔끔한 리포지토리 패턴, Docker 우선 로컬 실행 환경을 간결하게 구성했습니다.

## 사전 요구 사항

- Docker 및 Docker Compose (Docker 없이 로컬 실행 시 Python 3.11+ 및 실행 중인 CUBRID 인스턴스)
- 저장소 체크아웃 후 작업 디렉터리: `templates/api-service-fastapi`

## 빠른 시작

저장소 루트에서 템플릿 디렉터리로 이동해 환경 파일을 만들고 스택을 시작합니다.

```bash
cd templates/api-service-fastapi
cp .env.example .env
docker compose up --build
```

서비스가 올라오면 아래 주소로 접속할 수 있습니다.

- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- 헬스 체크: `http://localhost:8000/health`

### 동작 확인 요청과 예상 응답

새 터미널에서 헬스 체크, 카테고리 생성, 항목 생성 순서로 동작을 확인합니다(`ItemCreate`는 양수 `category_id`와 선택적 `val` 필드를 사용합니다). 아래 응답은 예시 형태입니다.

```bash
curl -sS http://localhost:8000/health
# 예시 응답: {"status":"ok","database":"connected"}

curl -sS -X POST http://localhost:8000/categories \
  -H 'Content-Type: application/json' \
  -d '{"name":"books","val":"cookbook"}'
# 예시 응답: {"id":1,"name":"books","val":"cookbook"}

curl -sS -X POST http://localhost:8000/items \
  -H 'Content-Type: application/json' \
  -d '{"name":"cookbook-item","val":"first item","category_id":1}'
# 예시 응답: {"id":1,"name":"cookbook-item","val":"first item","cnt":0,"file_data":null,"category_id":1,"category":{"id":1,"name":"books","val":"cookbook"}}
```

## 기본 포트 노출 범위와 데이터 초기화

Compose는 CUBRID 브로커(`127.0.0.1:33000`)와 API(`127.0.0.1:8000`)를 **현재 호스트(`127.0.0.1`)에만** 게시합니다.
실습용 `dba` 계정에는 비밀번호가 없으므로 브로커는 다른 네트워크 인터페이스에 노출하지 않습니다.
다른 머신에서 API에 접근해야 한다면 의도적으로 `API_HOST_IP`를 설정하세요(예: `API_HOST_IP=0.0.0.0 docker compose up --build` 또는 `.env`에 추가).

데이터베이스 파일은 명명된 Docker 볼륨 `cubrid_data`와 `cubrid_databases`에 저장됩니다.

- `docker compose down`: 컨테이너만 중지하며 데이터베이스 볼륨은 보존합니다.
- `docker compose down -v`: 컨테이너와 볼륨을 모두 삭제해 템플릿을 빈 데이터베이스로 초기화합니다.

## 이전 Compose 파일로 띄운 스택 업그레이드

CUBRID는 데이터베이스를 생성한 컨테이너의 호스트 이름을 기록합니다. 이전 Compose 파일은 고정 호스트 이름이 없거나(`#413` 이전) `cubrid-api-service`를 사용했습니다. 현재 파일은 `CUBRID_DB_HOST: localhost`를 사용하므로, 기존 볼륨을 유지한 채 재시작하면 `-353 Failed to connect to database server` 오류로 헬스 체크가 실패할 수 있습니다.

`templates/api-service-fastapi` 디렉터리에서 한 번만 호스트를 `localhost`로 맞춥니다.

```bash
docker compose up -d cubrid
docker compose exec -T -u cubrid cubrid sh -c 'sed -i -E "s/^(testdb[[:space:]]+[^[:space:]]+[[:space:]]+)[^[:space:]]+/\1localhost/" "$CUBRID_DATABASES/databases.txt"'
docker compose restart cubrid
docker compose up -d
```

기존 데이터가 필요 없다면 대신 `docker compose down -v` 후 `docker compose up --build`로 새로 시작하면 됩니다.

## 프로젝트 구조

```text
app/
├── main.py          # FastAPI 앱 팩토리, lifespan, CORS
├── config.py        # pydantic-settings 기반 설정
├── database.py      # SQLAlchemy 엔진/세션/Base
├── models.py        # cookbook_items, cookbook_categories
├── schemas.py       # 요청/응답 모델
├── crud.py          # 리포지토리 패턴 CRUD 로직
└── routes/
    ├── categories.py  # /categories CRUD 엔드포인트
    ├── health.py      # GET /health
    └── items.py       # Item CRUD 엔드포인트
```

## API 엔드포인트

- `GET /health` → `{"status": "ok", "database": "connected"}`
- `GET /categories?skip=0&limit=20` → 페이지네이션된 카테고리 목록
- `GET /categories/{category_id}` → 단일 카테고리 조회
- `POST /categories` → 카테고리 생성
- `PUT /categories/{category_id}` → 카테고리 수정
- `DELETE /categories/{category_id}` → 카테고리 삭제(해당 카테고리의 모든 항목도 함께 삭제됨)
- `GET /items?skip=0&limit=20` → 페이지네이션된 항목 목록
- `GET /items/{item_id}` → 단일 항목 조회
- `POST /items` → 항목 생성(존재하는 카테고리의 `category_id` 필수)
- `PUT /items/{item_id}` → 항목 수정
- `DELETE /items/{item_id}` → 항목 삭제

카테고리를 먼저 만든 뒤 `category_id`(필수 필드)로 해당 카테고리를 참조하는 항목을 생성합니다.

카테고리를 삭제하면 ORM `cascade="all, delete-orphan"`에 의해 해당 카테고리에 속한 모든 항목도 함께 삭제됩니다.

## n8n에서 API 호출하기

[`recipes/13-n8n-workflow/`](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/templates/api-service-fastapi/recipes/13-n8n-workflow/README.md)(영문)에 가져오기용 n8n 워크플로가 있습니다. 항목을 만들고, 다시 읽고, 목록을 조회하고, 거절되는 요청도 한 번 보여 줍니다. n8n은 이 템플릿 옆에서 별도 컨테이너로 실행하며, 템플릿은 n8n에 의존하지 않습니다. Python 레시피와 달리 자체 테스트 스위트는 없습니다.

## 환경 설정

환경 변수(`.env.example` 참고):

- `DATABASE_URL` (기본값 `cubrid+pycubrid://dba@cubrid:33000/testdb`)
- `APP_HOST` (기본값 `0.0.0.0`)
- `APP_PORT` (기본값 `8000`)

`app/config.py`의 추가 설정:

- `APP_NAME`
- `DEBUG`
- `CORS_ORIGINS`

## 개발 참고 사항

- 시작 시 `Base.metadata.create_all()`로 테이블이 자동 생성됩니다.
- 모든 SQLAlchemy 쿼리는 ORM 및 쿼리 빌더로 파라미터화됩니다.
- 기본 키(`PRIMARY KEY`)나 `UNIQUE` 제약이 있는 컬럼에는 `index=True`를 추가하지 마세요. CUBRID는 이미 인덱스가 있는 컬럼에 중복 인덱스 생성을 거부하므로 `create_all()`이 실패합니다.
- Docker 없이 로컬에서 실행하려면 다음 명령을 사용합니다.

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- `recipes/` 아래 각 레시피는 `CUBRID_TEST_URL`이 설정되면 실제 CUBRID에서, 설정되지 않으면 건너뛰는 테스트 스위트를 포함합니다.

## 관련 문서

- [FastAPI 빠른 시작](quickstart-fastapi.md)
- [한국어 README](../README.ko.md)
- [영문 FastAPI 서비스 템플릿 README](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/templates/api-service-fastapi/README.md)
