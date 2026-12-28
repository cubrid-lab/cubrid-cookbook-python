# 처음 실행할 때 생기는 문제

첫 쿼리가 성공하기 전에 자주 만나는 오류의 원인과 해결 방법입니다. CUBRID가 SQL을
다르게 처리해서 생기는 문제는
[알려진 문제](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/KNOWN_ISSUES.md)와
[CUBRID 특이점과 함정](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/pitfalls/README.md)을
보세요.

명령은 [입문 튜토리얼](first-cubrid.md)과 [시작하기](getting-started.md)가 쓰는 저장소 루트의
실습 환경을 기준으로 합니다. FastAPI와 SQLAlchemy 빠른 시작에는 별도의 실습 환경이 있고 `scripts`
폴더가 없습니다. 이 경우 `docker compose` 명령은 빠른 시작 폴더에서 실행하되, 이 페이지에서 실습
환경을 시작하거나 `python scripts/wait_for_cubrid.py`를 실행하는 곳에서는 대신 다음 명령을 실행하세요.

```bash
docker compose up -d --wait cubrid
```

데이터베이스가 실행 중이 아니면 시작하고, 데이터베이스가 응답하면 오류 없이 끝납니다. 그 실습 환경의
다른 해결 방법은 각 빠른 시작 페이지에 있습니다.

대부분의 문제는 다음 두 가지로 확인할 수 있습니다. 저장소 폴더에서 실행하세요.

```bash
docker compose ps                     # 실습 환경이 실행 중인지, 어느 포트인지
python scripts/wait_for_cubrid.py     # 데이터베이스가 응답하는지
```

준비 확인이 `CUBRID is ready: the in-container csql query passed.`로 끝나면
데이터베이스는 정상입니다. 문제는 Python 환경이나 접속 설정에 있습니다.

## Docker가 실습 환경을 시작하지 못함

**증상:** `docker: command not found`가 나오거나, `docker compose version`이 실패하거나, 명령이
`failed to connect to the docker API`(이전 버전은 `Cannot connect to the Docker daemon`)로 멈춥니다.

**원인:** Docker나 Compose v2가 설치되지 않았거나, Docker 데몬이 실행 중이 아닙니다.

**해결:** Compose v2가 포함된 [Docker](https://docs.docker.com/get-docker/)를 설치하고
실행하세요. `docker compose version`이 버전을 출력해야 합니다. 이 명령은 데몬이 실행 중이 아니어도
버전을 출력하므로 `docker info`도 실행하세요. 오류 없이 끝나야 합니다.

## 33000 포트가 이미 사용 중

**증상:** `docker compose up`이 `Bind for 127.0.0.1:33000 failed: port is already allocated`를
출력합니다.

**원인:** 다른 프로그램이 포트를 쓰고 있습니다. 이 저장소의 다른 폴더에서 시작한 실습 환경인
경우가 많습니다.

**해결:** `docker ps --filter publish=33000`으로 찾으세요. 이 저장소의 실습 환경이라면 그 폴더에서
`docker compose stop`을 실행하고, 아니라면 직접 시작한 프로그램을 멈추세요. 내가 만들지 않은
컨테이너나 볼륨은 지우지 마세요. 실패한 시작이 컨테이너를 남기므로, 다시 시도하기 전에 이 폴더에서
`docker compose down`을 실행하세요. 데이터는 유지됩니다. `-v`는 붙이지 마세요.

## 데이터베이스가 준비되지 않음

**증상:** `CUBRID readiness failed within ...`이 나오거나, `docker compose ps`가 계속
`health: starting` 또는 `unhealthy`를 보여 줍니다.

**원인:** 처음 시작할 때는 데이터베이스를 만드느라 1분쯤 걸릴 수 있습니다. 그보다 오래 걸리면
컨테이너 로그에 이유가 있습니다.

**해결:** 1분쯤 기다렸다가 `python scripts/wait_for_cubrid.py`를 다시 실행하세요. 그래도 실패하면
`docker compose logs cubrid`를 읽어 보세요. 로그에 `-353`이 있으면
다음 항목을 보세요. 데이터베이스가 응답한 뒤에도 30초까지는
`health: starting`으로 보일 수 있으며, 정상입니다.

## Compose 변경 뒤 데이터베이스가 열리지 않음

**증상:** 저장소를 업데이트하거나 Compose 파일을 바꾼 뒤
`-353 Failed to connect to database server`가 나옵니다.

**원인:** CUBRID는 데이터베이스와 함께 이전 컨테이너의 호스트 이름을 기록해 두는데, 새
컨테이너의 이름은 다릅니다. **데이터는 그대로 있습니다.**

**해결:** [시작하기](getting-started.md)의 "2026년 10월 실습 환경 변경 전에 만든 실습 환경"을
따라 하세요. 빠른 시작의 실습 환경이라면 대신 그 빠른 시작 페이지의 `-353` 항목을 따라 하세요.
`make docker-clean`과 `docker compose down -v`는 데이터를 지우므로 실행하지 마세요.

## Apple Silicon

**증상:** Apple Silicon Mac에서 이미지의 플랫폼 `linux/amd64`가 호스트와 다르다는 경고가 나오거나,
첫 시작이 느립니다.

**원인:** CUBRID 이미지는 x86_64용으로만 배포되어 Docker가 에뮬레이션으로 실행합니다.

**해결:** 경고 자체는 문제가 아닙니다. 첫 시작이 실패했다고 판단하기 전에 더 기다려 보세요. 이
저장소의 페이지는 Linux x86_64에서만 확인합니다. Mac에서 컨테이너가 멈추면 `docker compose logs
cubrid` 출력과 함께
[알려 주세요](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/new/choose).

## Python이 패키지를 찾지 못함

**증상:** `ModuleNotFoundError`나
`sqlalchemy.exc.NoSuchModuleError: Can't load plugin: sqlalchemy.dialects:cubrid.pycubrid`가
나옵니다.

**원인:** 이 터미널에서 가상 환경이 활성화되지 않았거나, 예제의 패키지가 설치되지 않았습니다. 두
번째 메시지는 `sqlalchemy-cubrid`가 없다는 뜻입니다.

**해결:** 가상 환경을 활성화하고, 실행하려는 예제의 요구 패키지를 설치하세요. 예를 들면:

```bash
source .venv/bin/activate
python -m pip install -r quickstart/first-cubrid/requirements.txt
```

SQLAlchemy를 쓰는 예제라면 그 예제의 `requirements.txt`나
`pip install 'sqlalchemy-cubrid[pycubrid]'`로 설치하세요.

`pip`이 `externally-managed-environment`로 멈추면 가상 환경 밖에서 실행한 것입니다.
[시작하기](getting-started.md)의 첫 부분대로 가상 환경부터 만드세요.

## Failed to connect to CUBRID broker

**증상:** `pycubrid.exceptions.OperationalError: failed to connect to CUBRID broker`가 나옵니다.

**원인:** 스크립트에 적힌 호스트와 포트에서 응답이 없습니다. 실습 환경이 실행 중이 아니거나, 아직
준비되지 않았거나, 다른 포트에 공개되어 있습니다.

**해결:** 시작하고 준비될 때까지 기다리세요.

```bash
docker compose up -d
python scripts/wait_for_cubrid.py
```

버전을 직접 정해 시작했다면 `CUBRID_VERSION=11.4 docker compose up -d`처럼 같은 버전으로 시작하세요.
변수를 빼면 Compose가 별도의 데이터베이스를 쓰는 CUBRID 11.2를 시작합니다. 예제는
`localhost:33000`에 접속하므로, `CUBRID_TEST_PORT`로 포트를 옮겼다면 찾지 못합니다.

## Failed to connect to database server

**증상:** `pycubrid.exceptions.DatabaseError: Failed to connect to database server, 'testdb', on the following host(s): ... (errno=-677, ...)`가
나옵니다.

**원인:** CUBRID 브로커는 응답하지만 데이터베이스 `testdb`가 응답하지 않습니다. 브로커가
데이터베이스보다 먼저 시작되므로, 실습 환경을 시작하거나 재시작한 직후 잠깐은 정상입니다. 계속
나온다면 데이터베이스가 열리지 않았거나, `testdb`가 없는 다른 CUBRID 서버가 33000 포트에서 응답하고
있는 것입니다.

**해결:** 먼저 준비 확인이 끝나기를 기다린 뒤 스크립트를 다시 실행하세요.

```bash
python scripts/wait_for_cubrid.py
```

준비 확인이 실패하면 위의 "데이터베이스가 준비되지 않음"을 보세요. 준비 확인은 통과하는데 오류가
계속되면 스크립트가 다른 서버에 접속하고 있을 가능성이 크니 위의 "33000 포트가 이미 사용 중"을
보세요.

## 로그인이 거부됨

**증상:** `User "..." is invalid. (errno=-165, ...)`나
`Incorrect or missing password. (errno=-171, ...)`가 나옵니다.

**원인:** 33000 포트에서 다른 CUBRID 서버가 응답하고 있습니다. 예제는 실습 환경의 설정인
데이터베이스 `testdb`, 사용자 `dba`, 빈 비밀번호를 가정합니다.

**해결:** 위의 "33000 포트가 이미 사용 중"을 따라 다른 서버를 멈추고 실습 환경을 시작하세요.
함께 쓰는 서버나 원격 서버에는 실습 환경의 설정을 절대 쓰지 마세요.

## 그래도 해결되지 않으면

실행한 명령, 전체 출력, `docker compose ps` 출력을 적어
[질문해 주세요](https://github.com/cubrid-lab/cubrid-cookbook-python/discussions). 비밀번호와
내부 호스트 이름은 먼저 지우세요.
