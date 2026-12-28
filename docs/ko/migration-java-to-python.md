# Java JDBC에서 Python으로 마이그레이션 가이드

> 🌐 [migration/java-to-python/README.md](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/migration/java-to-python/README.md)의 한국어 번역입니다. 영어 원문이 표준이며, 명령·식별자·예제 파일은 원문과 같습니다.

> **데이터 마이그레이션이 필요 없습니다.** CUBRID의 JDBC 드라이버와 Python 드라이버(`pycubrid`)는 동일한 CAS 브로커 프로토콜을 사용하므로 기존 데이터베이스, 스키마, 데이터를 그대로 유지하면서 애플리케이션 접근 계층만 Python으로 옮길 수 있습니다.

Python 안에서 기존 공식 C 확장 `CUBRIDdb` 드라이버를 `pycubrid`로 옮기는 경우는 별도의 [CUBRIDdb에서 pycubrid로 이전](migration-cubriddb-to-pycubrid.md) 가이드를 참고하세요.

## 사전 요구 사항

- Python 3.11+ 및 실행 중인 CUBRID 인스턴스(기본: `localhost:33000`, `testdb`, `dba`)
- 작업 디렉터리: `migration/java-to-python`

```bash
cd migration/java-to-python
pip install -r requirements.txt
```

## 왜 마이그레이션할까요?

| 항목 | Java (JDBC) | Python (pycubrid) | Python (SQLAlchemy) |
|------|-------------|--------------------|---------------------|
| 연결 설정 | 8–12줄 | 4줄 | 3줄 |
| CRUD (전체 사이클) | 약 60줄 | 약 25줄 | 약 20줄 |
| 배치 INSERT (1K행) | 약 30줄 | 3줄 (`executemany`) | 2줄 (`add_all`) |
| 트랜잭션 처리 | 수동 `try`/`catch`/`finally` | `with` 컨텍스트 매니저 | 세션 자동 롤백 |
| 오류 처리 | Checked exception | Python 예외 | SQLAlchemy 예외 |
| ORM 통합 | JPA/Hibernate (복잡) | SQLAlchemy (간결) | 내장 |

### 코드 줄 수 비교

```text
                         Java JDBC    pycubrid    SQLAlchemy
Connection               12           4           3
Single INSERT            8            3           2
SELECT + iterate         15           5           4
Transaction block        20           6           5
Batch INSERT (1K rows)   30           3           2
─────────────────────────────────────────────────────────
Total                    85           21          16
Reduction                —            75%         81%
```

## 성능 참고

[벤치마크 결과](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/performance)에 따르면 최근 최적화 이후 `pycubrid`는 다음과 같은 성능을 보입니다.

- **연결**: 새 엔진과 새 연결로 실행한 쿼리 약 5.9 ms vs 풀링 약 0.8 ms (`pycubrid 1.10.0`, 2026-10-09)
- **단건 INSERT + COMMIT**: 행당 약 36 ms (`pycubrid 1.10.0`, 2026-10-09)

> 행마다 `COMMIT`하면 약 28 rows/s, 500행마다 `COMMIT`하면 약 1,279 rows/s입니다(`pycubrid 1.10.0`). 쓰기 작업은 배치로 묶어 커밋하세요.
> 이전 0.5.0 수치는 [벤치마크 결과](https://github.com/cubrid-lab/cubrid-cookbook-python/tree/main/performance)에 이력 자료로 남아 있습니다.

## 예제 파일 안내

| 파일 | 다루는 내용 |
|------|-------------|
| [`01_connection.py`](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/migration/java-to-python/01_connection.py) | 연결 패턴 — JDBC `DriverManager` → `pycubrid.connect()` |
| [`02_crud_dbapi.py`](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/migration/java-to-python/02_crud_dbapi.py) | DB-API CRUD — `PreparedStatement` → 파라미터화 쿼리 |
| [`03_crud_orm.py`](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/migration/java-to-python/03_crud_orm.py) | SQLAlchemy ORM CRUD — JPA Entity → `Mapped` 클래스 |
| [`04_transaction.py`](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/migration/java-to-python/04_transaction.py) | 트랜잭션 패턴 — `try`/`catch`/`finally` → `with` 블록 |
| [`05_batch_operations.py`](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/migration/java-to-python/05_batch_operations.py) | 배치 작업 — `addBatch`/`executeBatch` → `executemany` |

## 마이그레이션 체크리스트

- [ ] Python 의존성 설치: `pip install -r requirements.txt`
- [ ] JDBC 연결 문자열을 `pycubrid.connect()` 호출로 교체
- [ ] `PreparedStatement`를 파라미터화된 `cursor.execute(sql, params)`로 교체
- [ ] `ResultSet` 순회를 `fetchall()` / `fetchone()` / `fetchmany()`로 교체
- [ ] `try`/`catch`/`finally`를 Python `with` 블록 또는 `try`/`except`/`finally`로 교체
- [ ] `addBatch`/`executeBatch`를 `cursor.executemany()`로 교체
- [ ] JPA 엔티티를 SQLAlchemy 모델로 교체(선택 사항 — `pycubrid` 단독 사용도 가능)
- [ ] CI/CD 파이프라인 전환(Maven/Gradle → pip/Poetry)
- [ ] 기존 CUBRID SQL 쿼리는 드라이버와 무관하게 그대로 실행

## 주의해야 할 핵심 차이점

1. **파라미터 표시자**: JDBC와 `pycubrid` 모두 `?`를 사용합니다.
2. **오토커밋 기본값**: JDBC는 기본이 ON이지만 `pycubrid`는 기본이 OFF입니다.
3. **리소스 정리**: JDBC는 `finally`에서 명시적으로 `close()`해야 하지만 Python은 `with` 문으로 정리할 수 있습니다.
4. **NULL 처리**: JDBC의 `wasNull()` 패턴 대신 Python은 자연스럽게 `None`을 반환합니다.
5. **타입 매핑**: Java 타입은 LOB을 제외하면 아래 표와 같이 Python 타입에 대응합니다.

### 타입 매핑

| CUBRID 타입 | Java 타입 | Python 타입 |
|-------------|-----------|-------------|
| `INT` | `int` | `int` |
| `BIGINT` | `long` | `int` |
| `DOUBLE` / `FLOAT` | `double` | `float` |
| `VARCHAR` / `CHAR` | `String` | `str` |
| `DATE` | `java.sql.Date` | `datetime.date` |
| `TIME` | `java.sql.Time` | `datetime.time` |
| `TIMESTAMP` | `java.sql.Timestamp` | `datetime.datetime` |
| `BLOB` / `CLOB` | `Blob` / `Clob` | 삽입은 `bytes` / `str`를 그대로 사용합니다(pycubrid 1.7.0 이상을 사용하세요. 이전 버전은 CLOB 텍스트의 줄바꿈 앞에 불필요한 백슬래시를 넣을 수 있습니다). 일반 pycubrid 커서는 NULL이 아닌 값을 `bytes` / `str`가 아니라 LOB 핸들 `dict`(`lob_type`, `lob_length`, `packed_lob_handle` 등)로 가져옵니다. [`fundamentals/pycubrid/06_lob.py`](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/fundamentals/pycubrid/06_lob.py)처럼 `pycubrid.Lob`으로 읽으세요. NULL LOB은 `None`입니다 |
| `NULL` | `null` + `wasNull()` | `None` |

## 관련 문서

- [영문 Java → Python 마이그레이션 가이드](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/migration/java-to-python/README.md)
- [CUBRIDdb에서 pycubrid로 이전](migration-cubriddb-to-pycubrid.md)
- [한국어 README](../README.ko.md)
