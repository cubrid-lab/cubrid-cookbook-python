# 로컬 RAG 템플릿 안내서: CUBRID, Qdrant, Ollama

> 🌐 [templates/rag/README.md](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/templates/rag/README.md)의 한국어 안내서입니다. 영어 원문이 표준이며, 명령과 템플릿 파일은 원문과 같습니다.

이 템플릿은 외부 클라우드 AI API 없이 로컬에서만 실행하는 **실행 가능한 로컬 전용 시연 예제**이며, 정부 정보 시스템을 위한 배포 또는 규정 준수 참고 자료가 아닙니다. 가상의 공공 서비스 문서 3건을 사용하며 실제 정부 기록이나 개인정보는 포함하지 않습니다.

## 구성 요소별 역할

1. **CUBRID**: 원본 문서 텍스트, 분할된 청크(chunk) 텍스트, 출처 참조(`sample://`)의 정본을 저장합니다.
2. **Qdrant**: 임베딩 벡터와 안정적인 CUBRID 식별자만 인덱싱해 유사도 검색을 수행합니다.
3. **Ollama**: `ingest.py` 실행 시 청크 임베딩을, `POST /ask` 요청 시 질문 임베딩을 생성하며(`nomic-embed-text`), 또한 `POST /ask`에서 CUBRID로부터 조회한 원문 청크를 바탕으로 번호가 붙은 출처와 함께 답변을 생성합니다(`qwen2.5:0.5b`).

컬렉션과 테이블은 `cookbook_rag_demo_*` 접두어를 사용하므로 기존 `templates/ai-agent/` 데이터와 충돌하지 않습니다.

## 사전 요구 사항과 최초 다운로드

- Python 3.11+ 및 Docker Compose(로컬 Ollama 모델을 실행할 메모리·디스크 여유 공간 필요)
- Docker 이미지: CUBRID 11.4, Qdrant 1.15.5, Ollama 0.12.3
- OpenAI API 키, 외부 클라우드 AI 서비스, LangChain 불필요
- 최초 실행 시 컨테이너 이미지, Python 패키지, Ollama 모델 2개(`nomic-embed-text`, `qwen2.5:0.5b`)를 내려받기 위한 인터넷 연결이 한 번 필요합니다. 캐시된 이후에는 오프라인 실행이 가능합니다.

## 실행 방법

저장소 루트에서 시작합니다.

```bash
cd templates/rag
docker compose up -d --wait
docker compose exec ollama ollama pull nomic-embed-text
docker compose exec ollama ollama pull qwen2.5:0.5b
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python ingest.py
uvicorn app:app --host 127.0.0.1 --port 8000
```

`--wait`는 CUBRID 헬스 체크가 통과할 때까지 기다립니다. 첫 실행은 `testdb` 생성 때문에 몇 분 걸릴 수 있으며 이후에는 더 빠릅니다. Windows에서는 사용 중인 셸에 맞는 가상환경 활성화 명령을 사용하세요.

## 질문 요청과 출처 포함 응답

새 터미널에서 샘플 질문을 보냅니다.

```bash
curl -sS http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"How can an Example City resident request a document?"}'
```

API는 `answer`와 `sources`(문서 제목, 가상 `sample://` 참조, CUBRID 청크 ID, 인용 번호)를 반환합니다. 아래는 응답 구조를 보여 주는 **예시 형태**이며, 실제 로컬 Ollama 모델 실행 시 문장은 달라질 수 있습니다.

```json
{
  "answer": "Example City residents can submit a document request through the public portal [1].",
  "sources": [
    {
      "citation": 1,
      "title": "...",
      "source_ref": "sample://...",
      "chunk_id": "..."
    }
  ]
}
```

`GET /health`는 프로세스 상태만 보고하며 DB·Qdrant·Ollama 준비 상태는 확인하지 않습니다. 응답의 인용 항목(`sources`)은 검색된 원문 청크를 가리키는 **출처 식별자**일 뿐, 모델이 생성한 답변의 사실 여부를 검증하지 않습니다.

## 중지 및 정리

- `docker compose down`: 컨테이너만 중지하고 데이터베이스·벡터·모델 볼륨은 유지합니다.
- `docker compose down -v`: **예제 데이터베이스, 벡터, 내려받은 모델 볼륨을 모두 삭제합니다.**

## 내 문서 테이블 사용하기

`ingest.py`는 행마다 문서가 하나씩 있는 기존 테이블이나 뷰를 읽을 수 있습니다. 필요한 컬럼은 ID, 제목, 본문, 답변이 인용할 출처 참조의 네 개입니다. 파이프라인은 이때도 자신의 `cookbook_rag_demo_*` 테이블에만 씁니다.

**API에 접근할 수 있는 모든 사람이 읽어도 되는** 문서만 인덱싱하세요. 이 예제에는 사용자 계정도 문서 권한도 없습니다. 아래의 "보안 및 프로덕션 주의 사항"을 보세요.

`ingest.py`는 서버와 데이터베이스를 하나만 사용하므로, 테이블은 파이프라인의 테이블과 **같은 데이터베이스**에 있어야 합니다. 다음 변수로 데이터베이스와, `cookbook_rag_demo_*` 테이블을 만들고 쓰는 계정을 지정합니다.

| 변수 | 기본값(예제의 컨테이너) |
|---|---|
| `CUBRID_HOST`, `CUBRID_PORT` | `127.0.0.1`, `33000` |
| `CUBRID_DATABASE` | `testdb` |
| `CUBRID_USER`, `CUBRID_PASSWORD` | `dba`, 빈 값 |

다른 데이터베이스를 쓴다면 다섯 개를 모두 지정하고 `dba`는 쓰지 마세요. `CREATE USER`로 만든 계정은 파이프라인의 테이블을 자기 소유로 만들 수 있습니다. 파이프라인은 문서 본문의 사본을 그 데이터베이스에 저장합니다. `uvicorn`도 같은 다섯 값으로 시작하세요.

먼저 일회용 데이터베이스에서 매핑을 시험하세요. `dba`로 실행합니다.

```sql
CREATE TABLE handbook_pages (
    page_no INT PRIMARY KEY,
    heading VARCHAR(200),
    body STRING,
    page_url VARCHAR(300)
);
INSERT INTO handbook_pages VALUES
    (1, 'Opening hours', 'The help desk is open from 09:00 to 17:00 on weekdays.', 'handbook/hours'),
    (2, 'Lost badge', 'Report a lost badge to the front desk on the same day.', 'handbook/badge');
CREATE USER rag_reader PASSWORD 'choose-a-password';
GRANT SELECT ON handbook_pages TO rag_reader;
```

테이블, 컬럼, 읽기 계정을 지정한 뒤 적재합니다.

```bash
export RAG_SOURCE_TABLE=dba.handbook_pages
export RAG_ID_COLUMN=page_no
export RAG_TITLE_COLUMN=heading
export RAG_TEXT_COLUMN=body
export RAG_SOURCE_COLUMN=page_url
export RAG_SOURCE_USER=rag_reader
export RAG_SOURCE_PASSWORD=choose-a-password
export RAG_CORPUS_NOTE='The passages come from the staff handbook.'
python ingest.py
```

`uvicorn`도 같은 `RAG_CORPUS_NOTE`로 시작하세요. 문서가 가상이라고 모델에 알려 주는 문장을 이 값이 대신합니다.

- **ID:** 테이블 이름(대소문자 구분 없음)과 ID 컬럼이 문서를 식별합니다. 행의 제목, 본문, 출처가 바뀌면 다음 `ingest.py`가 그 문서를 교체합니다. `RAG_SOURCE_TABLE`을 다른 이름으로 바꾸면, 소유자를 뺀 `handbook_pages`로 바꿀 때도 모든 문서가 다시 추가되므로 먼저 아래의 "처음부터 다시"를 따르세요.
- **본문이 `CLOB`이거나 여러 컬럼에 있을 때:** 뷰를 매핑하세요. 예를 들어 `CREATE VIEW handbook_docs AS SELECT page_no, heading, CLOB_TO_CHAR(body_clob) AS body, page_url FROM ...`처럼 만들고 뷰에 `SELECT` 권한을 주세요.
- **값:** 모든 컬럼에 값이 있어야 합니다. 제목, 본문, 출처가 비어 있으면 적재가 멈춥니다. 제목은 200자, 출처 참조는 300자까지입니다. CUBRID 11에서는 더 긴 값에서도 적재가 멈추며, 그 앞의 문서는 이미 저장된 상태입니다. 긴 값은 뷰에서 `SUBSTR(heading, 1, 200) AS heading`처럼 줄이세요.
- **갱신:** 변경한 뒤 `ingest.py`를 다시 실행하세요. 매번 테이블 전체를 읽으며, 행이 없어진 문서는 지우지 않습니다.
- **처음부터 다시:** 샘플 문서와 내 문서는 같은 인덱스를 씁니다. 내 테이블은 그대로 두고 파이프라인이 쓴 것만 모두 지우려면, `CUBRID_USER` 계정으로 테이블 두 개를 삭제하고 벡터 컬렉션도 삭제한 뒤 다시 적재하세요.

  ```sql
  DROP TABLE cookbook_rag_demo_chunks;
  DROP TABLE cookbook_rag_demo_documents;
  ```

  ```bash
  curl -X DELETE http://127.0.0.1:6333/collections/cookbook_rag_demo_vectors
  ```

## 오프라인 검증

일반 CI는 Ollama·Qdrant 같은 AI 서비스를 기동하지 않으며, Docker·CUBRID·Ollama 없이도 결정론적 단위 테스트를 실행할 수 있습니다(`templates/rag` 디렉터리 기준).

```bash
pip install pytest
python -m pytest tests/test_offline.py -q
```

`tests/test_live_source.py`는 테이블 매핑의 CUBRID 쪽을 검사합니다. `SELECT` 권한만 있는 계정으로 문서를 읽어 저장하고, 인용된 청크를 별도의 쿼리 결과와 비교합니다. Qdrant와 Ollama는 고정된 대역으로 바꿉니다. 이 예제의 테이블이 없는 일회용 데이터베이스가 필요하고, 데이터베이스가 없으면 건너뛰며, CI에는 포함되지 않습니다.

```bash
CUBRID_TEST_URL="cubrid+pycubrid://dba@localhost:33005/testdb" python -m pytest tests/test_live_source.py -q
```

전체 end-to-end 예제는 실행 방법의 명령을 수행한 뒤 실제 답변과 CUBRID 기반 인용을 직접 확인하세요. 이 예제는 CUBRID 11.2/11.4 양쪽에 대한 CI 검증을 주장하지 **않습니다**. Compose 스택은 11.4로 고정되어 있으며 AI 서비스는 저장소의 일반 CI에서 기동되지 않습니다.

`ingest.py`를 다시 실행하면 동일한 안정 소스 ID의 행과 Qdrant 벡터만 교체됩니다. CUBRID 커밋과 Qdrant 업데이트는 **원자적이지 않으므로** 동기화 실패 시 조회를 멈추고 적재를 다시 실행하세요. 샘플 JSON에서 문서를 제거해도 기존 행은 자동으로 삭제되지 않으므로 수동 정리 또는 실제 동기화 작업이 필요합니다.

## 보안 및 프로덕션 주의 사항

Compose 포트는 `127.0.0.1`에만 바인딩되며, 비밀번호 없는 `dba` 계정은 **일회용 로컬 샘플 데이터 전용**입니다. 이 포트를 외부에 노출하지 말고, API의 모든 사용자가 읽어도 되는 문서만 인덱싱하세요. 프로덕션 적용 전에는 적재용과 읽기 전용 조회용으로 분리된 최소 권한 계정, 검색 **전** 문서 단위 인가, 데이터 분류·비식별화, 임베딩/LLM 데이터 취급 검토, 속도 제한, 타임아웃, 감사 로그, 보안 테스트를 구현해야 합니다. 사용자 신원, 멀티테넌시, 문서 인가는 여기에 **구현되어 있지 않습니다**. 프롬프트 지시문은 보안 경계가 아니며 모델은 부정확하거나 근거 없는 답변을 낼 수 있습니다. 인용은 출처 식별자일 뿐이며 생성된 텍스트의 모든 문장이 사실임을 검증하지 않습니다.

이 예제는 라이브 마이그레이션, 변경 데이터 캡처(CDC), 삭제 정합성 보정, 재시도 큐, 시스템 간 트랜잭션 보장을 의도적으로 다루지 않습니다. CUBRID 프로덕션 지원이 필요하면 이 데모를 운영 도구나 재해 복구 솔루션으로 취급하지 말고 공식 지원 채널을 이용하세요.

## 관련 문서

- [영문 로컬 RAG 템플릿 README](https://github.com/cubrid-lab/cubrid-cookbook-python/blob/main/templates/rag/README.md)
- [한국어 README](../README.ko.md)
