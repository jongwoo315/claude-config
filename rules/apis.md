## Notion API

**Notion REST 호출은 `"$HOME/.claude/tools/notion-api/notion-api"`로만 한다.** `curl`로 직접
부르지 않는다. API 버전과 키 고르기는 도구가 정한다.

**페이지·블록을 읽고 쓰는 것은 `notion-api`로만 한다.** Notion MCP는 `notion-api`로 안 되는
일(DB 이동, 아래 §DB 만들기)에만 쓴다.

- 왜: MCP는 JSON이 아니라 Notion식 마크다운을 받아서 아래 §페이지 작성 포맷의 JSON 값이 그대로
  안 맞는다. 2026-12-09 cheongyak-rag 세션이 MCP로 h3를 쓰다가 `{color="gray_bg"}`가 제목 글자로
  들어가고 회색 배경이 빠졌다

```bash
notion-api [--work] METHOD /v1/PATH [BODY|-]   # BODY = JSON 파일 경로, - 는 stdin
notion-api [--work] ds DATABASE_ID             # data source id 출력
notion-api [--work] upload FILE [CONTENT_TYPE] # 파일 업로드 → file_upload id 출력 (블록에 붙이는 건 따로)
```

- 키는 `~/plab`·`~/work` 아래면 회사 키, 그 외는 개인 키를 도구가 고른다. 다른 디렉터리에서
  plab/plabfootball 페이지를 다룰 때만 `--work`를 붙인다
- DB 조회·페이지 생성은 database id가 아니라 **data source id**로 한다
  (`/v1/data_sources/{ds}/query`, `parent.data_source_id`)

### 자주 쓰는 페이지

| 페이지        | 용도                        | Database ID                            | Data source ID                         |
| ------------- | --------------------------- | -------------------------------------- | -------------------------------------- |
| 프로젝트 진행 | 개인 태스크 트래킹 (DEV-xx) | `29241e61-65c0-801f-9529-cabf8cad919b` | `29241e61-65c0-80e4-aaf5-000bcafbb440` |
| Dev Scraps    | TIL, 개념 정리, 기술 스크랩 | `76e9673e-d91b-41b2-9779-c0940040f542` | `35232b99-ebe7-458e-9ee2-8ff4154b2782` |

**프로젝트 작업 컨텍스트에서는 "프로젝트 진행" 페이지를 최우선으로 참고할 것.**

### Notion 검색

- 태스크 검색 시 프로퍼티 기반 조회 사용 (제목 검색 대신)
- 예: `프로젝트`, `상태`, `ID` 프로퍼티로 필터링

### DB 만들기 — 기본은 전체 페이지 DB

**따로 이유가 없으면 전체 페이지 DB로 만든다** (`is_inline: false`). 일반 페이지를 하나 만들고
그 안에 inline DB를 넣지 않는다. DB를 설명하는 글은 페이지 본문 문단이 아니라 **DB 설명란**
(`description`)에 쓴다.

- 생성: `POST /v1/databases`에 `"is_inline": false`, `"description": [...]`. 부모는 DB가 놓일 페이지다
- inline으로 만드는 것은 jw가 요청했거나, 다른 글 중간에 표처럼 보여야 할 때뿐이다
- 이미 있는 inline DB를 바꾸려면 `PATCH /v1/databases/{id}`에 `is_inline: false`·`description`을 보내고,
  Notion MCP `notion-move-pages`로 DB를 감싸던 페이지의 부모로 옮긴 뒤 감싸던 페이지를 휴지통에 넣는다.
  DB id와 data source id는 그대로라 그 id를 쓰는 잡은 안 깨진다
- API로는 DB를 컬럼 블록 안에 넣을 수 없다. 부모 페이지 맨 아래에 붙으므로 컬럼 배치는 jw가 끌어서 옮긴다
- 왜: 2026-12-01 Career 페이지의 `Q&A — ML 시스템 설계 · AI 기초`·`Dojo 면접 질문`이 「페이지 + 설명 문단 + inline DB」
  꼴이었다. jw가 전체 페이지 DB로 바꾸고 이 규칙을 넣으라고 했다

### 페이지 작성 포맷

**모든 Notion 페이지에 적용된다.** 스크랩·TDR·TIL·태스크 본문 전부. 스킬마다
따로 적지 말고 여기를 따를 것 — 사본을 두면 갈라진다.

| 규칙 | 내용 |
| --- | --- |
| 헤딩 | **h2, h3만.** h1 금지, h4 이하 금지 |
| h2 색 | `"color": "yellow_background"` |
| h3 색 | `"color": "gray_background"` |
| 빈 문단 | **h2 앞에만** 하나 (첫 h2 제외). **h3 앞에는 넣지 않는다** |
| 구분선 | `divider` **금지** |
| 취소선 | `strikethrough` **금지** |
| 코드 | 원문에 코드가 있으면 code block으로 살린다 |

```json
{ "type": "heading_2",
  "heading_2": { "rich_text": [{"text":{"content":"제목"}}],
                 "color": "yellow_background" } },
{ "type": "paragraph", "paragraph": { "rich_text": [] } },   ← h2 앞 빈 문단
{ "type": "heading_3",
  "heading_3": { "rich_text": [{"text":{"content":"소제목"}}],
                 "color": "gray_background" } }
```

**shell에서 JSON을 직접 조립하지 말 것.** 한글 프로퍼티명과 긴 본문이 섞여 따옴표
사고가 난다. python으로 payload 파일을 만든 뒤 도구에 파일 경로로 넘긴다.

#### 기존 블록 고치기 — `PATCH /v1/blocks/{block_id}`

**색만 보내면 400이 난다.** 부분 업데이트가 될 것 같지만 heading 블록은
`rich_text`를 같이 보내야 받는다 (2026-08-19 실측).

```json
{"heading_3": {"color": "gray_background"}}                    → HTTP 400
{"heading_3": {"rich_text": [...], "color": "gray_background"}} → OK
```

기존 `rich_text`를 그대로 되돌려 보낼 때는 `plain_text`가 아니라 **원본 객체의
`annotations`까지 옮긴다** — 안 그러면 굵게·링크가 조용히 사라진다.

**블록 순서는 못 바꾼다.** 이동 API가 없다. 중간에 끼워 넣을 때는 append에
`position`을 준다. 이미 있는 블록을 위로 올리려면 새로 만들고 원본을 지우는 수밖에
없으므로, **페이지를 다시 짤 땐 옮기지 말고 위에 새로 쌓는 쪽이 싸다.**

```json
PATCH /v1/blocks/{page_id}/children
{"children": [...], "position": {"type": "after_block", "after_block": {"id": "<이 블록 바로 뒤에 넣는다>"}}}
```

옛 꼴 `"after": "<id>"`는 `notion-api`가 쓰는 버전(`2026-03-11`)에서 400
(`body.after should be not present`)으로 거절된다 (2026-10-27 실측).

#### 크기 제한 — 페이지가 아니라 **요청 하나**에 걸린다

페이지가 최종적으로 담는 양에는 제한이 없다. 나눠 보내면 얼마든지 쌓인다.

| 대상 | 한도 | 초과하면 |
| --- | --- | --- |
| `text.content` (rich_text 객체 하나) | **2000자** | 같은 문단 안에서 **rich_text 객체를 여럿으로 나눈다** (배열 100개까지). 문단을 쪼개지 말 것 — 화면에 없던 줄바꿈이 생긴다 |
| 배열 요소 (rich_text 등) | 100개 | |
| 한 요청의 블록 | **1000개** | 페이지를 먼저 만들고 `PATCH /v1/blocks/{page_id}/children`로 이어 붙인다 |
| 한 요청 페이로드 | **500KB** | 위와 같이 분할 |

2000자는 **서식 규칙이 아니라 직렬화 세부사항이다.** 긴 문단을 눈에 보이게
쪼갤 이유가 없다. (2026-08-16 공식 문서 확인. 이전 문구는 "넘으면 문단을
쪼갠다", "블록 100개 초과 시 분할"이었는데 둘 다 틀렸다 — 블록 한도는 1000개다.)

## Jira API

- Email: `$PLAB_WORK_EMAIL` / Server: `$PLAB_JIRA_HOST` — 둘 다 `~/.zshenv`.
  `~/.zshenv`는 비대화형 shell에도 자동 적용돼 `source` 없이 값이 보인다.
  (구 규칙 "`$JIRA_EMAIL` env var 금지, 하드코딩할 것"은 폐기 — 당시엔 그 변수가
  zshenv에 정의돼 있지 않아 빈 값이었던 것이지 전달 자체가 문제가 아니었다.)
  비었으면 하드코딩하지 말고 `printenv PLAB_WORK_EMAIL`로 먼저 확인할 것.
- **IMPORTANT:** Use `/rest/api/3/search/jql` instead of deprecated `/rest/api/3/search`
- **Priority 설정:** name 대신 **ID 사용** (name에 비표준 문자 포함 시 실패). ID 매핑: `1`=Critical, `2`=High, `3`=Medium, `4`=Low

```bash
# Correct - use search/jql endpoint
# IMPORTANT: pipe to jq to bypass RTK rewrite (RTK curl wrapper breaks -u auth)
curl -s -u "$PLAB_WORK_EMAIL:$JIRA_API_TOKEN" \
  "https://$PLAB_JIRA_HOST/rest/api/3/search/jql?jql=assignee=currentUser()+ORDER+BY+updated+DESC&maxResults=5" \
  | jq .
```

### 상태 전이 (transition)

**status를 PUT으로 못 바꾼다.** `POST /rest/api/3/issue/{key}/transitions`에 **transition id**를
보내야 한다. 그리고 **id를 하드코딩하지 말 것** — 같은 목표 상태로 가는 transition이 여럿이고
(`In Dev`로 가는 길이 `71`·`121` 둘), 어느 것이 뜨는지는 **그 이슈의 현재 상태**에 달렸다.
목표 상태명으로 매번 조회한다.

```bash
jira_move() {   # $1=이슈 키, $2=목표 상태명
  local id
  id=$(curl -s -u "$PLAB_WORK_EMAIL:$JIRA_API_TOKEN" \
        "https://$PLAB_JIRA_HOST/rest/api/3/issue/$1/transitions" \
        | jq -r --arg s "$2" '.transitions[] | select(.to.name==$s) | .id' | head -1)
  [ -n "$id" ] || { echo "transition 없음: $1 -> $2 (현재 상태에서 갈 수 없다)" >&2; return 1; }
  curl -s -o /dev/null -w '%{http_code}\n' -X POST \
    -u "$PLAB_WORK_EMAIL:$JIRA_API_TOKEN" -H 'Content-Type: application/json' \
    -d "{\"transition\":{\"id\":\"$id\"}}" \
    "https://$PLAB_JIRA_HOST/rest/api/3/issue/$1/transitions"   # 204면 성공
}
```

**DEV 프로젝트 상태 (2026-08-28 실측):** `To Do` · `In Dev` · `Ready to Deploy` · `Done` ·
`Stashed`. **`In Progress`는 없다** — 작업 중 상태의 이름은 `In Dev`다.

**예외 — 이슈 유형에 따라 워크플로가 다르다.** 2026-10-07 ISMS 에픽 하위 티켓(DEV-8412 등)은
`In Dev`로 가는 길이 없고 `In Progress`(id 91)가 작업 중 상태였다. 위 상태 목록을 외우지 말고
`jira_move`가 `transition 없음`을 내면 그 이슈의 transitions를 조회해 이름을 확인한다.

`transition 없음`이 뜨면 현재 상태에서 목표로 가는 길이 없는 것이다. 하드 실패시키지 말고
그 사실만 보고할 것 — 워크플로는 프로젝트마다 다르고 바뀐다.

### 이슈 생성 — assignee를 항상 넣는다

**`POST /rest/api/3/issue`에 `assignee`를 빼면 담당자 없이 만들어진다.** DEV 프로젝트는
기본 담당자가 없다. `setup-work` 스킬은 assignee를 넣지만, 스킬 없이 curl로 직접 만든
티켓은 빠졌다(DEV-9062, 2026-09-04 생성 — ISMS 에픽 하위 4건 중 하나).

```bash
ME=$(curl -s -u "$PLAB_WORK_EMAIL:$JIRA_API_TOKEN" "https://$PLAB_JIRA_HOST/rest/api/3/myself" | jq -r .accountId)
# payload fields에:  "assignee": {"accountId": "<$ME>"}
```

사용자가 다른 담당자를 지정하지 않았으면 `myself`로 넣는다. 만든 뒤 응답 키로
`GET .../issue/<key>?fields=assignee`를 한 번 찍어 비어 있지 않은지 본다.

**`PUT /issue/{key}`로 필드를 고칠 때 `assignee`를 payload에 넣지 않는다** — `null`로 보내면
담당자가 지워진다. 2026-09-07 18:21에 DEV-7770·7772·8819 세 건의 담당자가 같은 시각
`워즈 → null`로 바뀌었다. API 토큰도 워즈 계정이라 changelog로는 사람이 한 것인지 구분이 안 된다.

### 본문 작성 포맷 (ADF)

description·댓글 모두 ADF(Atlassian Document Format)다. 위 §Notion 페이지 작성
포맷과 같은 뜻이되, **색을 넣는 방식이 다르다.**

| 규칙 | 내용 |
| --- | --- |
| 헤딩 | **h2, h3만.** `heading` 노드 `attrs.level` |
| h2 색 | `textColor` **`#a54800`** (주황) |
| h3 색 | `textColor` **`#44546f`** (진회색) |
| 빈 문단 | **h2 앞에만** 하나 (첫 h2 제외) |
| 구분선 | `rule` 노드 **금지** |
| 취소선 | `strike` mark **금지** |

```json
{"type":"heading","attrs":{"level":2},
 "content":[{"type":"text","text":"제목",
   "marks":[{"type":"textColor","attrs":{"color":"#a54800"}}]}]}
```

**`backgroundColor` mark는 쓰지 않는다.** ADF에 존재하고 API도 받지만
다크모드에서 못 쓴다 — 2026-08-16 실측:

- Atlassian이 `@atlaskit/editor-palette`로 hex를 테마 토큰에 다시 매핑한다.
  라이트모드용 연노랑 `#fff0b3`이 **어두운 갈색으로 뒤집혔다.**
- mark는 블록이 아니라 **text 노드**에 붙는다. 헤딩이 두 줄로 접히면 배경이
  줄마다 끊겨 오른쪽 끝이 들쭉날쭉해진다. Notion 헤딩은 블록 전체가 칠해진다.

`textColor`는 `code`·`link` mark와 **같이 못 쓴다** (ADF 제약). 링크나 인라인
코드가 든 헤딩에는 색을 빼거나 그 부분만 나눈다.

색은 다크모드 기준으로 골랐다. 회색 계열은 다크모드에서 **본문보다 어둡게**
보여 헤딩이 뒤로 물러난다 — 그걸 알고 고른 값이다.

**payload를 shell에서 조립하지 말 것.** 한글과 중첩 JSON이 섞인다. python으로
파일을 만든 뒤 `--data-binary @file`로 보낸다.

## 지표 조회 — Grafana와 CloudWatch 둘 다 본다

**Datadog은 쓰지 않는다** (2026-11-03 jw). 지표는 아래 두 곳에 나뉘어 있어서 한쪽만 보면 빠진다.

| 대상 | 어디서 보나 |
| --- | --- |
| BE 2.0 (`social-backend-prod`) 요청량·5xx·p99·엔드포인트별 지표, DB·Redis·외부 API 응답 | **Grafana** (AMP). 온콜 요약 대시보드 uid `plab20-oncall-summary` |
| v1 Django (`Prod-env-1` EB) | **CloudWatch** — EB Health·이벤트, ALB `RequestCount`·5xx·`TargetResponseTime` |
| RDS·ElastiCache·ECS 서비스 수·Lambda·알람 | **CloudWatch** |

- **Grafana(AMP)에는 v1 Django 지표가 없다.** BE 2.0만 싣는다. v1 엔드포인트별 지표는 이제 어디에도 없다 —
  v1은 ALB 단위(전체 요청·5xx·응답시간)까지만 본다
- 상태 확인을 요청받으면 두 곳을 다 조회하고, 어느 쪽에서 본 값인지 같이 적는다

## Grafana (Amazon Managed Grafana)

plabfootball 관측 대시보드. BE 2.0 지표는 여기서 본다.

자격증명은 `~/.zshenv`의 `PLAB_GRAFANA_*`. 저장소에 절대 쓰지 않는다.
`PLAB_GRAFANA_URL` `PLAB_GRAFANA_WORKSPACE_ID` `PLAB_GRAFANA_SA_ID` `PLAB_GRAFANA_TOKEN`

**토큰은 `~/.zshenv` 인라인이 아니라 `~/.config/plab/grafana-token`(0600)에 있다.**
AMG 토큰은 `secondsToLive` 상한이 30일이라 매달 재발급되는데, 갱신 스크립트가
`~/.zshenv`를 자동 편집하게 두면 DB 자격증명과 같은 파일을 매달 sed로 건드리게 된다.
`~/.zshenv`는 그 파일을 읽어 `PLAB_GRAFANA_TOKEN`으로 export만 한다.

| 항목 | 값 |
| --- | --- |
| 인증 (브라우저) | SAML — Google Workspace. 사람이 볼 때만 |
| 인증 (헤드리스) | 서비스 계정 토큰 `Authorization: Bearer $PLAB_GRAFANA_TOKEN` |
| 서비스 계정 | `claude-code-jw` (id 128, Admin) |
| 토큰 만료 | 30일. `~/plab/jobs`의 `grafana-token-rotate` 잡이 매일 07:23 확인, 7일 이내면 재발급 |
| 데이터소스 | Amazon Managed Prometheus · CloudWatch · X-Ray |

```bash
# 대시보드 목록 (jq 파이프 필수 — RTK가 JSON을 { key: type }로 뭉갠다)
curl -s -H "Authorization: Bearer $PLAB_GRAFANA_TOKEN" \
  "$PLAB_GRAFANA_URL/api/search?limit=200" | jq -r '.[]|"\(.type) \(.title) \(.uid)"'

# 대시보드 1개의 패널 쿼리 전문 — 지표를 새로 짜기 전에 이걸 먼저 읽는다
curl -s -H "Authorization: Bearer $PLAB_GRAFANA_TOKEN" \
  "$PLAB_GRAFANA_URL/api/dashboards/uid/prod-api-latency" | jq '.dashboard.panels'

# 데이터소스 uid 조회 (아래 ds/query에 필요)
curl -s -H "Authorization: Bearer $PLAB_GRAFANA_TOKEN" \
  "$PLAB_GRAFANA_URL/api/datasources" | jq -c '[.[]|{name,type,uid}]'
```

**PromQL 직접 실행** — 스크린샷을 읽지 말고 값을 가져온다.

```bash
NOW=$(python3 -c 'import time;print(int(time.time()*1000))'); FROM=$((NOW-3600000))
curl -s -X POST "$PLAB_GRAFANA_URL/api/ds/query" \
  -H "Authorization: Bearer $PLAB_GRAFANA_TOKEN" -H "Content-Type: application/json" \
  -d "{\"from\":\"$FROM\",\"to\":\"$NOW\",\"queries\":[{\"refId\":\"A\",
       \"datasource\":{\"type\":\"prometheus\",\"uid\":\"<uid>\"},
       \"expr\":\"<promql>\",\"instant\":true,\"intervalMs\":60000,\"maxDataPoints\":1}]}" \
  | jq '.results.A.frames[0].data.values'
```

BE 2.0 지표는 `service_name="social-backend-prod"` 라벨을 쓴다
(`http_server_request_duration_seconds_{bucket,count,sum}`).

**AWS CLI로는 대시보드·메트릭을 못 읽는다.** `aws grafana`는 컨트롤 플레인
(`describe-workspace`, 서비스 계정 관리)뿐이다. 데이터는 위 HTTP API로만 나온다.

**서비스 계정 관리는 `aws grafana` CLI로 한다** (2026-08-07 CLI 2.36.18로 업그레이드 후 가능).

```bash
AWS_PROFILE=plab aws grafana list-workspace-service-accounts \
  --workspace-id "$PLAB_GRAFANA_WORKSPACE_ID" --region ap-northeast-2
AWS_PROFILE=plab aws grafana list-workspace-service-account-tokens \
  --workspace-id "$PLAB_GRAFANA_WORKSPACE_ID" --service-account-id "$PLAB_GRAFANA_SA_ID" \
  --region ap-northeast-2
```

이 계열은 AMG가 Grafana 10.4를 지원하며 추가됐다(2024-05). 버전을 외우지 말고 확인할 것 —
`aws grafana help | grep -c service-account`가 0이면 CLI가 오래된 것.

**갱신 잡은 여전히 boto3를 쓴다.** launchd에서 `aws`가 PATH에 있으리라 가정하지 않고,
날짜 연산(`expiresAt`의 `+09:00` 오프셋)이 jq·macOS `date` 양쪽에서 지저분하기 때문이다.
인터프리터는 `~/.pyenv/versions/jobs-tools/bin/python` (python 3.13.2 + boto3).

⚠️ **launchd(`zsh -lc`)의 `python3`는 `/usr/bin/python3`(3.9.6)다.** `.zshrc`를 안 읽어
pyenv가 초기화되지 않기 때문 — 예약 실행에서만 시스템 python으로 떨어진다(2026-08-07 실측).
PyYAML은 시스템 python에 들어 있어 `bin/jobs`는 우연히 돌지만, boto3 같은 건 없다.

**스케줄 스크립트는 인터프리터를 절대경로로 고정할 것.** shim(`~/.pyenv/shims/python3`)도
쓰지 말 것 — `pyenv global`을 따라가므로 대화형 shell에서 버전을 한 번 바꾸면 무인 잡이
죽는다 (2026-08-07 global 3.9.10 → 3.13.2 전환에 실제로 깨졌다). 전용 virtualenv를 쓴다.

## AWS Credentials

**프로파일 전환 규칙 (모든 AWS CLI/SDK 사용 전 필수):**

| 디렉토리               | AWS Profile | 용도               |
| ---------------------- | ----------- | ------------------ |
| `~/work/*`, `~/plab/*` | `plab`      | $PLAB_GH_ORG 업무 |
| 그 외                  | `default`   | 기본값             |

```bash
# ~/work/ 또는 ~/plab/ 에서
AWS_PROFILE=plab aws ...

# 그 외
aws ...  # default profile 사용
```
