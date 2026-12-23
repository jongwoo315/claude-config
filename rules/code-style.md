# 코드 작성 규칙 — 언어 공통

모든 언어에 적용한다. 예시는 python이다. `rules/karpathy-guidelines.md`가 「얼마나 쓰나」를 다루고,
이 파일은 「어떻게 놓고 어떻게 부르나」를 다룬다.

2026-12-21 jw가 `cheongyak-rag` 코드를 읽고 쓴 피드백(`~/prv/cheongyak-rag/proj_feedback.md`)에서 만들었다.
아래 「사례」는 전부 그 repo에서 나왔다. 이름·utils·예외·python 절에는 jw의 노션 Dev Scraps
(주제 Python · 카테고리 🤔 FFT, 20개 페이지)의 내용을 더했다. 파이썬 클린 코드 책은 아직 반영하지 않았다.

## 이름

- 함수 이름은 「동사 + 대상」으로, 이름만 보고 무엇을 하는지 맞힐 수 있어야 한다
  - `build()`처럼 대상이 없는 이름은 쓰지 않는다 → `build_bm25_index()`
  - 사례: `search_current()`는 무엇을 찾는지 안 보인다. `_route()`·`Route`는 판정을 합친다는 뜻이 안 보인다
- 반환값을 받는 변수도 그 값이 무엇인지 이름에 쓴다
  - 사례: `current = search_current(oc, client)`, `p = _resolve(p, as_of)`
- 한 글자 변수는 반복문 인덱스와 짧은 lambda에만 쓴다. 파라미터에는 쓰지 않는다
- 필드·플래그 이름은 「무엇이 어떻게 됐나」를 쓴다
  - 사례: `Verdict.forced`는 「코드가 모델 판정을 UNVERIFIABLE로 바꿨다」는 뜻인데 이름으로는 못 맞힌다 →
    `overridden_to_unverifiable`
- 이름이 안 읽혀서 docstring·주석으로 설명해야 하면 설명을 붙이지 말고 이름을 바꾼다
- 클래스·변수·파라미터·`@property`는 명사로 짓는다
- 아래 동사는 너무 넓어서 거의 항상 더 정확한 말이 있다. 쓰지 않는다:
  `get` `run` `process` `make` `handle` `do` `compare`
- 동사는 함수가 하는 일에 맞춰 고른다

| 하는 일 | 동사 |
| --- | --- |
| 디스크·네트워크에서 읽는다 | `fetch` `load` `read` |
| 디스크·네트워크에 쓴다 | `save_to` `send` `write_to` |
| 참/거짓을 돌려준다 | `is_` `has_` `can_` |
| 모아서 계산한다 | `calculate` `extract` `analyze` |
| 문자열을 받아 해석한다 / 문자열을 만든다 | `parse` / `render` |
| 오류 목록을 돌려준다 | `validate` |
| 데이터에서 항목을 찾는다 | `find` `search` `match` |
| 타입을 바꾼다 | `<a>_to_<b>` |
| 인자나 전역 상태를 바꾼다 | `update` `add` `remove` `set` |
| 테스트 | `test_<대상>_<동작>` |

## 모듈과 패키지

- 한 모듈은 한 역할이다. 실행 진입점(`main`)이 있는 모듈에 다른 모듈만 쓰는 함수를 두지 않는다
  - 사례: `retrieval/index_db.py`에 `main`이 있는데, `explain()`·`nearest()`는 `index_db_report.py`만 부른다
- 여러 기능이 같이 쓰는 정의는 전용 모듈에 모은다. 패키지마다 하나, 작으면 프로젝트에 하나.
  한 기능만 쓰는 타입·예외는 그 기능 폴더 안에 둔다
  - 예외 클래스 → `errors.py`
  - DB 테이블 정의 → `tables.py` (테이블을 정의하는 방식도 하나로 맞춘다. 사례: `law_versions.py`는
    `sa.Table(...)`을 바로 쓰고 `notice.py`는 `_define()` 함수를 거친다)
  - 여러 모듈이 주고받는 데이터 타입 → `models.py`
  - 프로젝트 전체 상수 → `constants.py`
- 공통 함수를 `utils.py` 하나에 몰지 않는다. `utils/` 폴더 아래 주제별 파일로 나눈다
  (`utils/datetimes.py`, `utils/jsonl.py`). Django의 `django.utils.timezone`·`django.utils.dateparse`가 같은 방식이다
  - `utils`: 프로그램 어디서나 쓰고 다른 모듈에 의존하지 않는 작은 함수
  - 특정 모듈을 돕고 그 모듈에 의존하는 함수는 `utils`가 아니라 그 모듈 옆에 둔다
- `_` 접두사는 「이 모듈 밖에서 안 쓴다」는 뜻이다. 다른 모듈에서 import하게 되면 `_`를 떼고 공용 모듈로 옮긴다
  - 사례: `notice_report._bullets`·`_table`을 리포트 모듈 5개가 import한다
- 같은 이름·같은 일을 하는 함수를 두 곳에 만들지 않는다. 두 번째가 필요해지는 순간 공용 모듈로 올린다
  - 사례: `ingest/law.py`와 `ingest/faq.py`에 `write_jsonl()`이 따로 있다 → `utils/jsonl.py` 하나로 합친다
- 패키지 하위 폴더는 기능별로 나눈다. 기술 종류(`models/`·`services/`)로 나누지 않는다
  - 파이프라인이면 단계가 곧 기능이다. RAG는 수집·검색·생성(`ingest/`·`retrieval/`·`generate/`)
- 기능 폴더 안에서 라이브러리 모듈과 일회성 리포트·평가 스크립트를 섞지 않는다. 스크립트는 하위 폴더(`reports/`)로 뺀다
  - 사례: 청약 RAG 단계 폴더마다 모듈 12~16개 중 5~6개가 리포트·평가 스크립트다

## 클래스

- 같은 상태나 같은 인자 묶음을 받는 함수가 여럿이면 클래스로 묶어 메서드로 만든다.
  모듈 함수를 나열하는 것이 기본값이 아니다
- 반대로 상태가 없고 메서드가 하나뿐이면 클래스로 만들지 않고 함수로 둔다
  (PyCon 2012 「Stop Writing Classes」)
- 데이터를 묶는 타입은 `dataclass` 하나로 통일한다. `NamedTuple`·tuple·dict를 같은 역할로 섞지 않는다
  (`to_dict`·`from_dict`를 두는 방식은 유지한다)
- 클래스 안 순서: 클래스 변수 → `__init__` → public 메서드 → private 메서드. 클래스 변수를 메서드 사이에 두지 않는다

## 파일 안 순서

- 위에서 아래로 읽힌다. 부르는 함수가 위, 그것이 부르는 함수가 바로 아래에 온다
  - 예외: `main()`은 모듈 맨 아래, `if __name__ == "__main__":` 바로 위에 둔다
  - 사례: `generate/rules.py`의 `rule_ineligible()`이 부르는 `first_rank_months()`가 한참 위에 있다
- 모듈 맨 위는 import → 상수 → (공용 모듈에 없는) 타입·예외 → 함수 순서다

## 함수

- 안 쓰는 파라미터를 남기지 않는다. 공통 시그니처 때문에 꼭 받아야 하면 `_query`처럼 `_`를 붙이고 이유를 한 줄 주석으로 쓴다
  - 사례: `rule_eligible(axis, query, profile)`의 `query`
- 함수 안에 함수를 정의하는 것은 바깥 변수를 잡아 두어야 할 때(데코레이터, 콜백)만 한다. 그 외는 모듈 함수나 메서드로 뺀다

## 예외와 assert

- 일어날 수 있는 실패(잘못된 입력, 파일 없음, API 오류)는 예외를 던진다. 직접 만든 예외 클래스를 쓰고,
  호출하는 쪽이 잘못 쓴 경우에는 `ValueError` 같은 내장 예외를 쓴다
- `assert`는 「여기 오면 코드에 버그가 있다」는 자리에만 쓴다. 입력 검증에 쓰지 않는다 — `python -O`로 실행하면 사라진다
- `assert` 식에 부작용을 넣지 않는다. 같은 이유로 사라지면 동작이 바뀐다
- `except Exception: pass`처럼 넓게 잡고 넘어가지 않는다. 구체적인 예외를 잡는다.
  꼭 전부 잡아야 하는 자리(오래 도는 프로세스의 최상위 루프)에서는 `logging.exception()`으로 스택 트레이스를 남긴다

## python

ruff를 켜고 규칙은 `select = ["E", "F", "I", "UP", "B"]`로 둔다. mutable 기본값(`B006`)·`== None`(`E711`)·
import 순서(`I001`)는 ruff가 잡으므로 여기 적지 않는다. 그 밖에 지킬 것:

- 빈 컨테이너는 `if not items:`로 보고 `len(items) == 0`을 쓰지 않는다
- comprehension은 `for` 하나·조건 하나까지다. 넘으면 반복문으로 쓴다
- 반복문 안에서 문자열을 `+=`로 이어 붙이지 않는다. 리스트에 담고 `''.join()`
- 줄바꿈은 `\` 대신 괄호로 감싸고, 연산자와 메서드 체인의 `.`은 줄 맨 앞에 둔다

## docstring

- **Google style**로 쓴다 (`Args:` · `Returns:` · `Raises:`). public 함수·클래스에는 반드시 쓴다
- 한 줄 요약 다음에 빈 줄, 그다음 섹션이다

```python
def fetch_law_version(oc: str, client: httpx.Client) -> LawVersion:
    """법령 API에서 현행 시행 버전을 가져온다.

    Args:
        oc: 법령 API 인증 키.
        client: 재사용할 HTTP 클라이언트.

    Returns:
        현행 시행일과 법령 ID.

    Raises:
        LawApiError: 응답 코드가 200이 아닐 때.
    """
```

## 다른 규칙과의 관계

- `karpathy-guidelines.md` §2 「한 번 쓰는 코드에 추상화를 만들지 않는다」와 ponytail 스킬의 「아무도 요청하지 않은
  추상화 금지」는 **기능 범위**를 정하는 규칙이다. 이 파일의 클래스 묶기·공용 모듈·이름 규칙은 추가 추상화가
  아니라 기본 구조로 보고, 충돌하면 이 파일을 따른다
- `karpathy-guidelines.md` §3 「기존 스타일을 따른다」: 새로 쓰는 코드에는 이 파일을 적용한다. 기존 코드는
  이번에 손대는 함수 범위 안에서만 맞추고, 파일 전체 정리는 따로 리팩터링 티켓으로 한다
