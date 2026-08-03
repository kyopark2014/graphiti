# Graphiti + Neo4j (local)

채팅 앱(`agentic-work/application`)이 남긴 `tasks.db` 대화를 **지식 그래프**로 만들고, Neo4j Browser에서 관계를 보는 로컬 도구입니다.

- **저장소**: Neo4j 5.26 (Docker)
- **추출·검색 AI**: LiteLLM Gateway (앱과 동일) — LLM `gpt-5.5`, Embedding `titan-embed-v2`
- **OpenAI 직접 키는 사용하지 않습니다**

---

## 동작 개요 (무엇을 하는가)

```text
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  tasks.db       │     │  Graphiti        │     │  Neo4j          │
│  (채팅 기록)    │────▶│  episode 추출    │────▶│  Entity / Edge  │
│  user↔assistant │     │  + 임베딩        │     │  + Episode      │
└─────────────────┘     └────────┬─────────┘     └────────┬────────┘
                                 │                        │
                                 ▼                        ▼
                        LiteLLM Gateway          Browser :7474
                        gpt-5.5 / titan-embed-v2   search.py
```

1. **읽기** — `data/tasks.db`에서 user 메시지와 바로 다음 assistant 답변을 한 쌍(**turn**)으로 묶습니다.
2. **Episode 만들기** — turn을 JSON으로 정리합니다 (user_id, task, prompt, reply, tools_used 등).
3. **Graphiti 처리** — LiteLLM의 `gpt-5.5`가 JSON에서 **엔티티·관계(fact)** 를 뽑고, `titan-embed-v2`가 벡터를 만듭니다.
4. **저장** — 결과가 Neo4j에 쌓입니다. Browser에서 그래프를 보고, `search.py`로 자연어 검색합니다.

**Neo4j**는 그래프 DB일 뿐 LLM을 호출하지 않습니다.  
**Graphiti**가 LiteLLM을 통해 “텍스트 → 관계 그래프” 변환을 담당합니다.

---

## 모델 설정

### 기본값

| 용도 | LiteLLM `model_name` | 실제 백엔드 (litellm-guide) | 설정 위치 |
|------|----------------------|-----------------------------|-----------|
| LLM (엔티티/관계 추출) | `gpt-5.5` | Bedrock Mantle `openai.gpt-5.5` | `.env` `GRAPHITI_LLM_MODEL` |
| Small LLM (보조·rerank) | `gpt-5.5` | 동일 | `.env` `GRAPHITI_SMALL_MODEL` |
| Embedding (검색 벡터) | `titan-embed-v2` | Bedrock `amazon.titan-embed-text-v2:0` | `.env` `GRAPHITI_EMBEDDING_MODEL` |
| Embedding 차원 | `1024` | Titan V2 기본 | `.env` `GRAPHITI_EMBEDDING_DIM` |

앱 UI 이름 **「OpenAI GPT 5.5」** ↔ 게이트웨이 id **`gpt-5.5`** 는 `agentic-work/application/llm_gateway_models.py`와 같습니다.

게이트웨이에 등록된 embedding 모델 (litellm-guide):

| `model_name` | 백엔드 | 비고 |
|--------------|--------|------|
| `titan-embed-v2` | Titan Text Embeddings V2 | **이 프로젝트 기본** |
| `titan-embed-v1` | Titan G1 | legacy |
| `cohere-embed-multilingual-v3` | Cohere Multilingual v3 | 한국어 등에 유리 |

다른 임베딩을 쓰려면 `.env`만 바꾸면 됩니다.

```bash
# 예: 다국어 임베딩
GRAPHITI_EMBEDDING_MODEL=cohere-embed-multilingual-v3
```

### 자격 증명 (앱과 동일)

| 항목 | 우선순위 |
|------|----------|
| Gateway URL | `.env` `LLM_GATEWAY_URL` → `agentic-work/application/config.json` `llm_gateway_url` |
| Gateway Key | `.env` `LLM_GATEWAY_KEY` → `agentic-work/application/config.json` `llm_gateway_key` |

`lib/client.py`는 위 설정으로:

- `OpenAIGenericClient` → `{gateway}/v1` + `gpt-5.5` (structured JSON: `json_object`)
- `OpenAIEmbedder` → `{gateway}/v1/embeddings` + `titan-embed-v2`
- `OpenAIRerankerClient` → 동일 LLM 클라이언트

```bash
# 현재 해석된 설정 확인 (graphiti_with_neo4j/ 에서)
python -c "from lib.config import llm_gateway_settings; s=llm_gateway_settings(); print({k:s[k] for k in ('url','model','small_model','embedding_model','embedding_dim','base_url')})"
```

### Embedding 모델이 게이트웨이에 없을 때

```bash
cd ../litellm-guide   # Documents/src/litellm-guide
python install/register_models.py --embeddings-only
```

---

## 구성

```text
graphiti/
├── README.md                 # 이 문서
├── data/
│   └── tasks.db              # 채팅 SQLite (기본 입력)
└── graphiti_with_neo4j/
    ├── docker-compose.yml    # Neo4j 5.26
    ├── .env.example          # 모델·Neo4j·DB 경로 기본값
    ├── requirements.txt
    ├── inspect_db.py         # tasks.db 요약 / episode 미리보기
    ├── ingest.py             # SQLite → Graphiti episodes
    ├── search.py             # hybrid search
    ├── clear_graph.py        # Neo4j 전체 삭제 (개발용)
    ├── cypher/explore.cypher
    └── lib/
        ├── config.py         # LiteLLM·Neo4j·tasks.db 경로
        ├── client.py         # Graphiti + LiteLLM 클라이언트
        ├── tasks_db.py       # SQLite → turns
        └── episodes.py       # turn → episode JSON
```

---

## 사전 요구사항

- Docker Desktop (또는 Docker Engine + Compose)
- Python 3.10+
- LiteLLM Gateway (`agentic-work/application/config.json`의 url/key) — 앱 LLM Gateway와 동일
- 게이트웨이에 `gpt-5.5`, `titan-embed-v2` 등록됨

> turn마다 LLM 호출이 발생합니다. 처음에는 `--limit 5`를 권장합니다.

---

## 1. Neo4j 기동

```bash
cd graphiti/graphiti_with_neo4j

cp .env.example .env
# LiteLLM URL/KEY는 기본적으로 agentic-work/application/config.json 사용
# 모델은 GRAPHITI_LLM_MODEL=gpt-5.5, GRAPHITI_EMBEDDING_MODEL=titan-embed-v2
# DB는 TASKS_DB_PATH=../data/tasks.db

docker compose up -d
docker compose ps
```

| URL / 포트 | 용도 |
|------------|------|
| http://localhost:7474 | Neo4j Browser (그래프 시각화) |
| `bolt://localhost:7687` | Graphiti SDK 연결 |

Browser 로그인: `neo4j` / `.env`의 `NEO4J_PASSWORD` (예시 기본값 `password`)

```bash
docker compose down          # 중지
docker compose down -v       # 데이터까지 삭제
```

---

## 2. Python 환경

```bash
cd graphiti/graphiti_with_neo4j

python3 -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

기본 DB: `../data/tasks.db` (`graphiti/data/tasks.db`)  
변경: `.env`의 `TASKS_DB_PATH` 또는 `--db`

---

## 3. tasks.db 확인

```bash
python inspect_db.py
python inspect_db.py --user ksdyb --sample 5
```

user→assistant 쌍을 turn으로 묶어, Graphiti에 넣을 episode JSON을 미리 봅니다.

---

## 4. Episode 인제스트

### Dry-run (Neo4j에 쓰지 않음)

```bash
python ingest.py --dry-run --limit 5
python ingest.py --dry-run --user ksdyb --limit 10
```

### 실제 적재

```bash
python ingest.py --limit 5                 # 처음 5턴 (권장)
python ingest.py --user ksdyb --limit 20   # 특정 사용자
python ingest.py --limit 0                 # 전체 (비용·시간 주의)
```

| 옵션 | 설명 |
|------|------|
| `--db PATH` | tasks.db 경로 |
| `--user ID` | 해당 user_id의 task만 |
| `--limit N` | 최대 turn 수 (`0` = 전체, 기본 20) |
| `--task-limit N` | 스캔할 task 수 상한 |
| `--group-id ID` | Graphiti group_id (기본: 생략) |
| `--group-by-user` | user_id를 group_id로 (Community 다중 DB 주의) |
| `--dry-run` | JSON만 출력 |

적재 중 Graphiti는 turn마다:

1. LiteLLM `gpt-5.5`로 entity/edge 추출  
2. LiteLLM `titan-embed-v2`로 임베딩  
3. Neo4j에 Episodic / Entity / RELATES_TO 저장  

---

## 5. 그래프 시각화 (Neo4j Browser)

1. http://localhost:7474 로그인  
2. Cypher 실행 후 결과의 **Graph** 뷰 선택  

```cypher
MATCH (a:Entity)-[r]->(b:Entity)
RETURN a, r, b
LIMIT 100;
```

```cypher
MATCH (e:Episodic)
RETURN e.name AS name, e.content AS content, e.created_at AS created_at
ORDER BY e.created_at DESC
LIMIT 20;
```

```cypher
MATCH (n)
RETURN labels(n) AS labels, count(*) AS count
ORDER BY count DESC;
```

더 많은 쿼리: [`graphiti_with_neo4j/cypher/explore.cypher`](graphiti_with_neo4j/cypher/explore.cypher)

---

## 6. 검색 (CLI)

임베딩 + 키워드 + 그래프를 섞은 Graphiti hybrid search입니다.

```bash
python search.py "AgentCore session"
python search.py "architecture diagram" --limit 15
python search.py "사용자가 요청한 AWS 조사"
```

---

## 7. 그래프 초기화 (개발용)

```bash
python clear_graph.py
# 확인 질문에 y

# 또는 볼륨까지 삭제
docker compose down -v && docker compose up -d
```

---

## Episode JSON 형태 (참고)

```json
{
  "user_id": "ksdyb",
  "task_id": "...",
  "task_title": "...",
  "model_name": "Claude 4.6 Sonnet",
  "skills_configured": ["architecture-drawer"],
  "mcp_servers": ["websearch"],
  "user_message": "...",
  "assistant_reply": "...",
  "tools_used": ["get_skill_instructions", "..."],
  "has_images": false,
  "message_ids": { "user": "...", "assistant": "..." }
}
```

긴 tool dump는 넣지 않고, 도구 이름 목록·요약 위주로 넣어 추출 품질과 비용을 맞춥니다.

---

## 트러블슈팅

### Neo4j 연결 실패

```bash
docker compose ps
docker compose logs neo4j
```

`bolt://localhost:7687`과 `NEO4J_PASSWORD`를 확인하세요.

### Gateway not configured

OpenAI 직접 키가 아니라 **LiteLLM**을 씁니다.  
`agentic-work/application/config.json`의 `llm_gateway_url` / `llm_gateway_key` 또는 `.env`의 `LLM_GATEWAY_*`를 확인하세요.

### Embedding / model not found

```bash
# litellm-guide에서 embedding 등록
python install/register_models.py --embeddings-only
```

`gpt-5.5`도 없으면 `python install/register_models.py`로 chat 모델까지 등록합니다.

### 429 Rate limit

`.env`에서 `SEMAPHORE_LIMIT=2`로 낮추고 `--limit`를 줄이세요.

### group_id 오류

로컬 Community Edition에서는 `--group-id`를 **생략**하는 것이 안전합니다.  
email 등 특수문자가 있는 user_id는 group_id로 그대로 쓸 수 없습니다.

### 인제스트가 느림

turn마다 LLM·임베딩 호출이 있어 정상입니다. `--limit 5`로 먼저 검증하세요.

---

## 관련 문서

- LiteLLM 모델 카탈로그: `../litellm-guide/install/models.py`
- [Graphiti GitHub](https://github.com/getzep/graphiti)
- [Graphiti Quickstart](https://github.com/getzep/graphiti/tree/main/examples)
