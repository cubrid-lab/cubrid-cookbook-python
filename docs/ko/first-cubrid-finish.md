# 5단원: 안전하게 마치기

> 🌐 [quickstart/first-cubrid/finish.md](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/quickstart/first-cubrid/finish.md)의 한국어 학습 경로입니다. 영어 원문이 표준이며, 코드와 출력은 원문과 같습니다.
>
> English: [Lesson 5: Finish safely](https://cubrid-lab.github.io/cubrid-cookbook-python/first-cubrid-finish/)

튜토리얼 테이블을 지우고, 끊겼거나 반복한 실행에서 복구하고, 의도한 것보다 많이 지우지 않게
실습 환경을 멈춥니다. [처음 만드는 CUBRID 데이터베이스](first-cubrid.md)의 5단원입니다.

## 시작하기 전에

- [3단원](first-cubrid-save-a-row.md) 이후라면 언제든, 단원이 도중에 멈췄을 때도 이 단원을
  실행할 수 있습니다.
- 가상 환경을 활성화한 채 `cubrid-cookbook-python` 폴더에 있어야 합니다. 새 터미널을
  열었다면 `cd cubrid-cookbook-python`과 `source .venv/bin/activate`를 다시 실행하세요.

## 선택 실습

이 짧은 실습은 선택 사항입니다. [3단원](first-cubrid-save-a-row.md)에서 저장한 두 행이
필요하므로, 테이블이 없다면 먼저 3단원을 실행하세요. 이 코드는 아무것도 커밋하지 않으므로
아래 정리 단계에서 테이블을 그대로 지울 수 있습니다.

가상 환경을 활성화한 채 `cubrid-cookbook-python` 폴더에서 실행하세요.

```bash
python - <<'PY'
import pycubrid

settings = {"host": "localhost", "port": 33000, "database": "testdb", "user": "dba", "password": ""}

first = pycubrid.connect(**settings)
try:
    cursor = first.cursor()
    cursor.execute(
        "SELECT comment FROM db_class WHERE class_name = ? AND owner_name = CURRENT_USER",
        ("cookbook_first_cubrid_notes",),
    )
    row = cursor.fetchone()
    if row is None:
        raise SystemExit("cookbook_first_cubrid_notes is missing: run lesson 3 first. Nothing was changed.")
    if row[0] != "created by the cubrid-cookbook first-cubrid tutorial":
        raise SystemExit(
            "cookbook_first_cubrid_notes was not created by this tutorial. Nothing was changed. "
            "Use a separate, disposable database for the tutorial."
        )
    cursor.execute(
        "SELECT note FROM cookbook_first_cubrid_notes WHERE note = ?",
        ("My first row",),
    )
    print("Parameterized read:", cursor.fetchall())
    cursor.execute(
        "INSERT INTO cookbook_first_cubrid_notes (note) VALUES (?)",
        ("Practice row",),
    )
    cursor.execute("SELECT COUNT(*) FROM cookbook_first_cubrid_notes")
    print("Before rollback, this connection sees rows:", cursor.fetchone()[0])
    first.rollback()
    cursor.execute("SELECT COUNT(*) FROM cookbook_first_cubrid_notes")
    print("After rollback, this connection sees rows:", cursor.fetchone()[0])
finally:
    first.close()

second = pycubrid.connect(**settings)
try:
    cursor = second.cursor()
    cursor.execute("SELECT COUNT(*) FROM cookbook_first_cubrid_notes")
    print("Second connection sees rows:", cursor.fetchone()[0])
finally:
    second.close()
PY
```

**확인.** 예상 출력:

```text
Parameterized read: [('My first row',)]
Before rollback, this connection sees rows: 3
After rollback, this connection sees rows: 2
Second connection sees rows: 2
```

`?` 자리 표시자 덕분에 `My first row`는 SQL이 아니라 값으로 처리됩니다. `rollback()`은
커밋하지 않은 실습용 행을 버려 같은 연결에서 행 수가 3에서 2로 줄고, 두 번째 연결은 커밋된 두 행만 남았음을 확인합니다.
같은 단계를 단원으로 다시 보려면 [3단원](first-cubrid-save-a-row.md)과
[4단원](first-cubrid-rollback.md)을 보세요.

실습은 먼저 현재 사용자가 소유한 테이블의 comment를 확인합니다(`owner_name = CURRENT_USER`:
CUBRID 11.4에서는 DBA가 다른 사용자의 같은 이름 테이블도 볼 수 있습니다). `03_rollback.py`와
`04_cleanup.py`가 쓰는 것과 같은 보호 장치이므로, 단원이 도중에 멈춘 뒤에도 안전하게 실행할 수
있습니다. 테이블이 없으면 아무것도 읽거나 쓰지 않고 다음 메시지를 출력합니다.

```text
cookbook_first_cubrid_notes is missing: run lesson 3 first. Nothing was changed.
```

같은 이름의 테이블이 있지만 이 튜토리얼이 만든 것이 아니라면 3단원도 그 테이블을 건드리지
않으므로 3단원을 다시 실행해도 해결되지 않습니다. 아무것도 읽거나 쓰지 않고 다음 메시지를
출력합니다.

```text
cookbook_first_cubrid_notes was not created by this tutorial. Nothing was changed. Use a separate, disposable database for the tutorial.
```

선택 피드백: 이 실습이나 단원이 불명확했다면
[개선 아이디어 양식](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/new?template=improvement_idea.yml)을
사용하세요. 설문, 텔레메트리, 스크린샷은 필요하지 않습니다.

## 튜토리얼 테이블 정리

[`04_cleanup.py`](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/quickstart/first-cubrid/04_cleanup.py)는
이 튜토리얼이 만든 경우에만 `cookbook_first_cubrid_notes`를 지웁니다. 그래서 언제든, 몇 번을
실행해도 안전합니다.

```bash
python quickstart/first-cubrid/04_cleanup.py
```

**확인.** 예상 출력:

```text
Dropped cookbook_first_cubrid_notes.
```

한 번 더 실행하면 `Nothing to clean up: cookbook_first_cubrid_notes does not exist.`가 출력됩니다.
같은 이름의 테이블이 있지만 이 튜토리얼이 만들지 않았다면
`cookbook_first_cubrid_notes was not created by this tutorial; it was left unchanged.`를
출력하고 아무것도 지우지 않습니다.

## 다시 실행하기

정리한 뒤 [2단원](first-cubrid-first-query.md)부터 다시 시작하세요. 데이터베이스는 그동안 계속
실행 중입니다.

## 단원이 중간에 끊겼다면

Ctrl-C를 눌렀거나 터미널이 닫혔다면:

- 커밋 전에 끊긴 단원은 아무것도 저장하지 않았습니다. 그 단원을 다시 실행하세요.
- 3단원이 `cookbook_first_cubrid_notes is left over from an earlier run.`을 출력하면
  `04_cleanup.py`를 실행한 뒤 3단원을 다시 실행하세요.
- `A table named cookbook_first_cubrid_notes already exists and was not created by this tutorial.`이
  출력되면 그 테이블은 다른 사람의 것입니다. 튜토리얼은 아무것도 바꾸지 않고, 그 테이블을 지우지도 않습니다.
  튜토리얼에는 별도의 일회용 데이터베이스를 사용하세요.
- 데이터베이스 자체가 멈췄다면 `docker compose up -d`와
  `python scripts/wait_for_cubrid.py`를 다시 실행하세요. 그래도 살아나지 않으면
  [처음 실행할 때 생기는 문제](troubleshooting.md)를 보세요.

## 실습 환경 멈추기

얼마나 지울지 고르세요. `cubrid-cookbook-python` 폴더에서 실행합니다.

| 명령 | 컨테이너 | 데이터 |
|------|----------|--------|
| `docker compose stop` | 멈춤. `docker compose start`로 다시 시작 | 남음 |
| `docker compose down` | 삭제 | 실습 환경의 Docker 볼륨에 남음. 다음 `docker compose up -d`에서 되살아남 |
| `docker compose down -v` | 삭제 | `testdb`까지 포함해 **삭제** |

`docker compose down -v`는 `docker-compose.yml`에 이름이 적힌 이 실습 환경의 볼륨만
지웁니다. 다른 컨테이너나 볼륨은 건드리지 않습니다. Python 환경에서 나오려면 `deactivate`를 실행하세요.

`CUBRID_VERSION=11.4 docker compose up -d`처럼 버전을 직접 정해 시작했다면, 다시 시작할 때도
같은 명령을 쓰세요. 변수를 빼면 Compose가 별도의 데이터베이스를 쓰는 CUBRID 11.2를 시작합니다.

## 다음 단계

- **pycubrid로 SQL 더 익히기**: [pycubrid 기초 예제](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/fundamentals/pycubrid/README.md)는
  같은 실습 환경에서 CRUD, prepared statement, 오류 처리, LOB 등으로 이어집니다.
- **SQL 문자열 대신 Python 객체로**: [SQLAlchemy 빠른 시작](quickstart-sqlalchemy.md).
- **작은 웹 API**: [FastAPI 빠른 시작](quickstart-fastapi.md).

연결, 브로커, 트랜잭션이 어떻게 동작하는지 더 깊이 알고 싶다면
[pycubrid 문서](https://github.com/cubrid-lab/pycubrid#readme)를 보세요.
