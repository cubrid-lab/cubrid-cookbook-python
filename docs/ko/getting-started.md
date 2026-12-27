# 시작하기 (한국어)

> 🌐 [GETTING_STARTED.md](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/GETTING_STARTED.md)의 사이트 번역입니다. 영어 원문이 표준이며, 페이지 번역은 경고 수준의 동기화 규칙을 따릅니다.

세 가지 경로 — 5분 첫 쿼리부터 자연어 MCP 세션까지. 패키지는 PyPI에서 설치되고 C 컴파일러는 필요 없지만, 예제와 실습 환경은 이 저장소 안에 있으므로 아래 경로는 저장소를 클론한 상태에서 실행합니다.

CUBRID가 처음이라면 초보자 튜토리얼 [처음 만드는 CUBRID 데이터베이스](first-cubrid.md)부터 시작하세요. 실습 환경과 연결 설정을 설명하고 한 단계씩 진행합니다. 이 페이지는 경로를 고르고, 전체 체크아웃을 검증하고, 예전 실습 환경을 복구하기 위한 것입니다.

## 시작하기 전에

이 저장소를 클론하고 가상 환경을 만든 뒤, 이 페이지의 모든 명령을 저장소 폴더에서 실행하세요.

```bash
git clone https://github.com/cubrid-lab/cubrid-cookbook-python.git
cd cubrid-cookbook-python
python3 -m venv .venv          # Python 3.11 이상
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

0단계와 1, 2번 경로가 실행하는 것은 클론 안에 있습니다. `make docker-up`과 예제 스크립트는 PyPI 패키지가 아니라 클론에 있습니다. 가상 환경을 쓰면 Debian, Ubuntu, Homebrew Python에서 `pip install`이 `externally-managed-environment` 오류로 실패하는 일도 없습니다.

선택 사항인 환경 재정의는 루트 [`.env.example`](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/.env.example)에 문서화되어 있습니다. 필요할 때만 `.env`로 복사하세요. Docker Compose는 루트 `.env`를 자동으로 불러와 그중 `CUBRID_VERSION`과 `CUBRID_TEST_PORT`만 읽습니다. 예제 파일을 `.env`로 복사해도 값이 셸에 내보내지지는 않습니다. `templates/ai-agent` 스크립트는 내보내진 환경에서 `CUBRID_*` 연결 설정을 읽으므로, 먼저 값을 내보내세요. 단, 신뢰할 수 있고 셸과 호환되는 `.env` 파일만 소스하세요(예: `set -a; source .env; set +a`). `DATABASE_URL` 소비자는 서로 다릅니다: `templates/ai-agent/05_chatbot_backend.py`는 내보낸 환경에서 직접 읽고, Flask와 FastAPI 예제는 자체 앱 `.env`/설정이 불러올 때만 사용하며, Peewee와 Tortoise 예제는 각 설정에서 읽습니다. 대시보드의 Compose 서비스와 Django 설정은 고정된 하드코딩 연결 값을 사용하고, Alembic 예제는 `fundamentals/alembic/alembic_programmatic.py`에 하드코딩된 URL을 사용하므로, 다른 곳을 가리켜야 하면 그 값들을 직접 수정하세요. 대부분의 예제는 기본값인 `localhost:33000/testdb`를 사용하므로 `.env` 파일이 필요 없습니다. `CUBRID_TEST_PORT`를 바꾸면 예제의 연결 설정도 함께 바꿔야 합니다. 예제는 여전히 33000을 가리킵니다.

## 0. CUBRID 시작 (모든 경로 공통)

```bash
make docker-up              # 127.0.0.1:33000의 CUBRID 11.2, 데이터베이스 testdb; 응답할 때까지 대기
```

`make docker-up`은 루트 `docker-compose.yml`의 서비스 `cubrid`에 대해 `docker compose up -d`를
실행한 뒤, 컨테이너 안에서 `testdb`가 쿼리에 응답할 때까지(최대 120초) 기다립니다. `make` 없이
쓰려면 `docker compose up -d`를 실행하고 직접 준비 상태를 확인하세요. 첫 시작 시 최대 1분 걸립니다.

```bash
docker compose exec cubrid csql -u dba testdb -c 'SELECT 1'
```

Docker 수명 주기 명령은 세 가지입니다.

| 명령 | 하는 일 | 데이터베이스 데이터 |
|---|---|---|
| `make docker-up` | 실습 환경 시작(`CUBRID_VERSION=11.4`로 다른 이미지 선택) | 지난 실행에서 유지 |
| `make docker-down` | 컨테이너와 네트워크를 멈추고 제거 | 이름 있는 볼륨에 **유지** |
| `make docker-clean` | 컨테이너, 네트워크, 볼륨 제거 | **삭제** |

`make up`과 `make down`은 `make docker-up`과 `make docker-down`의 별칭입니다.
브로커는 `127.0.0.1`에서만 대기합니다. `CUBRID_TEST_PORT=<포트>`로 다른 호스트 포트에 공개할 수
있지만(예: 별도 `COMPOSE_PROJECT_NAME`의 두 번째 실습 환경), 예제와 `make verify`는 실습 환경이
`33000`에 있다고 가정합니다.

### 2026년 10월 실습 환경 변경 전에 만든 실습 환경

`docker-compose.yml`은 데이터베이스를 이름 있는 볼륨에 보관하고 호스트 `localhost`로
등록하므로(`CUBRID_DB_HOST`), 어떤 새 컨테이너든 그 데이터베이스를 엽니다(#385, #436).
이전 파일로 시작한 실습 환경은 새 파일이 컨테이너를 처음 다시 만들 때 열리지 않습니다.
CUBRID가 이전 컨테이너의 호스트 이름(`cubrid-cookbook` 또는 임의의 컨테이너 ID)을 기록해
두었기 때문입니다(`-353 Failed to connect to database server`). 데이터는 그대로 남아 있으니,
저장소 폴더에서 아래와 같이 복구하세요. **데이터를 지우는 `make docker-clean`이나
`docker compose down -v`는 실행하지 마세요.** 필요한 데이터가 있다면 먼저 따로 복사해 두세요.

데이터베이스가 이미 이름 있는 볼륨에 있다면(모든 CUBRID 11.2 실습 환경, 또는 #385 이후에
시작한 11.4 실습 환경), 데이터베이스가 `localhost`를 가리키게 하고 다시 시작합니다. 11.4
실습 환경이면 첫 명령에 `CUBRID_VERSION=11.4`를 붙이세요.

```bash
docker compose up -d
docker compose exec -T -u cubrid cubrid sh -c 'sed -i -E "s/^(testdb[[:space:]]+[^[:space:]]+[[:space:]]+)[^[:space:]]+/\1localhost/" "$CUBRID_DATABASES/databases.txt"'
docker compose restart cubrid
python3 scripts/wait_for_cubrid.py
```

`CUBRID_VERSION=11.4`로 #385 이전에 시작한 실습 환경이라면, 데이터베이스가 이름 없는 볼륨에
있습니다. 저장소를 업데이트하기 전에 그 볼륨을 기록하고 실습 환경을 멈추세요.

```bash
OLD=$(docker inspect "$(docker compose ps -aq cubrid)" --format '{{range .Mounts}}{{if eq .Destination "/home/cubrid/CUBRID/databases"}}{{.Name}}{{end}}{{end}}')
docker compose stop
```

그다음 저장소를 업데이트하고(`git pull`), 데이터베이스를 새 이름 있는 볼륨에 복사한 뒤
호스트 이름을 고치고 실습 환경을 시작합니다.

```bash
CUBRID_VERSION=11.4 docker compose create
NEW=$(docker inspect "$(docker compose ps -aq cubrid)" --format '{{range .Mounts}}{{if eq .Destination "/home/cubrid/CUBRID/databases"}}{{.Name}}{{end}}{{end}}')
docker run --rm -v "$OLD":/from:ro -v "$NEW":/to --entrypoint sh cubrid/cubrid:11.4 -c 'cp -a /from/. /to/ && sed -i -E "s/^(testdb[[:space:]]+[^[:space:]]+[[:space:]]+)[^[:space:]]+/\1localhost/" /to/databases.txt && chown cubrid:cubrid /to/databases.txt'
CUBRID_VERSION=11.4 docker compose up -d
python3 scripts/wait_for_cubrid.py
```

데이터가 돌아온 것을 확인한 뒤 `docker volume rm "$OLD"`로 이전 사본을 지우세요.

## 1. 5분 만에 첫 쿼리 (pycubrid)

```bash
pip install pycubrid
python fundamentals/pycubrid/01_connect.py
```

기대 출력은 CI가 CUBRID 11.2와 11.4에서 검증합니다 — `fundamentals/pycubrid/expected/01_connect.expected`와 비교해 보세요. 여기서부터 `fundamentals/`가 CRUD, 트랜잭션, 파라미터화 쿼리, 컬렉션, LOB, 윈도우 함수를 안내합니다 — `expected/` 폴더가 있는 모든 디렉터리는 `make verify`로 검증됩니다.

## 2. ORM과 애플리케이션 템플릿 (sqlalchemy-cubrid)

```bash
pip install 'sqlalchemy-cubrid[pycubrid]'   # SQLAlchemy 2.x와 pycubrid를 끌어옴
python fundamentals/sqlalchemy/01_connect_and_session.py
```

프로덕션형 시작점은 `templates/`에 있습니다 — FastAPI 서비스, Flask 앱, Django 앱, Streamlit 대시보드, Celery 비동기 워커, pandas 배치 ETL, AI 에이전트 예제(`templates/ai-agent`: 에이전트 상태, MCP 도구 체인, RAG 메타데이터). 대시보드는 원커맨드 데모입니다:

```bash
cd templates/dashboard
docker compose up -d           # CUBRID 11.4 + Streamlit at http://localhost:8501
```

대시보드도 자체 CUBRID를 `127.0.0.1:33000`에 게시하므로 0단계의 랩과 동시에 실행할 수 없습니다. 0단계에서 랩을 시작했다면 먼저 저장소 루트에서 `make docker-down`으로 중지하고(데이터는 유지됩니다), 나중에 `make docker-up`으로 다시 시작하세요.

## 3. 데이터베이스 위의 자연어 (cubrid-mcp-server)

```bash
uvx cubrid-mcp-server          # stdio MCP 서버; CUBRID_* 환경 변수 필요
```

Claude Desktop / Claude Code / Cursor 설정 블록은 [cubrid-mcp-server README](https://github.com/cubrid-lab/cubrid-mcp-server#mcp-client-integration)에 있습니다. 연결되면 이렇게 물어보세요:

1. "이 데이터베이스에 어떤 테이블이 있어?" → `all_table_names`
2. "`cookbook_sales` 구조 보여줘" → `describe_table`
3. "매출 상위 5개 상품은?" → `execute_query` (읽기 전용)
4. "orders 테이블 지워줘" → 읽기 전용 화이트리스트가 **거부** (이 거부가 바로 기능입니다)

## 전체 체크아웃 검증

Python 3.11 이상의 가상 환경을 사용하세요:

```bash
python3 -m venv .venv && source .venv/bin/activate   # Python 3.11 이상
make deps                     # 드라이버, pytest, 모든 예제의 requirements
make test                     # 1. 단위·모의 테스트: 데이터베이스와 Docker 불필요
make docker-up                # CUBRID를 시작하고 준비될 때까지 대기
make verify                   # 2. 전체 라이브 검증 (데이터베이스 두 개가 더 필요, 아래 참조)
```

표준 순서는 `make test` 다음 `make verify`입니다. `make deps`는 한 번의 pip 호출로 모두 설치하며 `PIP_CONSTRAINT`를 따릅니다. `make test`는 결과를 `test-results/test/`(`summary.json`과 묶음별 JUnit 파일)에 기록합니다.

`make verify`는 전체 라이브 검증입니다. 모든 골든에 더해 FastAPI 퀵스타트, Flask/FastAPI, Django/Celery, Streamlit, AI 에이전트/MCP/RAG, 마이그레이션, 성능 테스트 묶음을 실행합니다. `make docker-up` 데이터베이스 외에 `CUBRID_TEST_URL`과 `CUBRID_DASHBOARD_TEST_URL`에 전용 빈 CUBRID 데이터베이스 두 개가 필요하며, 연결할 수 없거나 건너뛴 테스트·빠진 패키지가 있으면 실패하고, 결과를 `test-results/verify/`(`summary.json`, `environment.json`, JUnit, 로그)에 기록합니다(레인별 증거는 계속 `.live-evidence/`에 남습니다). 데이터베이스를 띄우는 방법은 [CONTRIBUTING.md](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/CONTRIBUTING.md#live-verification)를 참고하세요.

### 고급: 디버깅용 레인

바꾼 예제만 확인하려면 부분 레인을 실행하세요. 부분 레인은 `PARTIAL: ...` 줄을 출력합니다. 통과해도 전체 검증이 아니며, 전체 검증은 완전한 `make verify`뿐입니다.

```bash
make verify-goldens           # 골든 기반 모든 예제를 로컬 CUBRID에 대해 실행 (VERIFY_PATHS=<dir>로 범위 축소)
```

`make verify-goldens`는 예제 요구 패키지가 빠져 있으면 "run `make deps` first"를 출력하고 바로 멈추며, 스크립트마다 `VERIFY_TIMEOUT`초(기본 60)로 실행 시간을 제한하고, 결과를 통과·불일치(mismatch)·실행 오류·타임아웃·정규화/읽기 오류·건너뜀으로 구분해 보고합니다. 테스트 묶음 레인(`make verify-web`, `make verify-ai-agent` 등)은 [CONTRIBUTING.md](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/CONTRIBUTING.md#advanced-debugging-lanes)에 있습니다.

## 다음 단계

| 목표 | 시작 위치 |
|---|---|
| 복사-수정형 시작점 | `templates/` |
| JDBC→Python 마이그레이션 | `migration/java-to-python/` |
| CUBRIDdb→pycubrid 드라이버 이전 | `migration/cubriddb-to-pycubrid/` |
| 성능 패턴 | `performance/` |
| CUBRID의 알려진 특성 | `pitfalls/`, `KNOWN_ISSUES.md` |
| 지원 버전 | `SUPPORT_MATRIX.md` |
