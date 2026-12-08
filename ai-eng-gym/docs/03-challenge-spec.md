# 03. 과제 패키지 규격

> 상태: 초안 v0.1 · 작성일 2026-12-08

모든 과제는 같은 규격의 **과제 패키지**로 만든다. 플랫폼 코드를 고치지 않고 패키지만 추가하면 새 과제가 생긴다.

## 1. 디렉터리 구조

```
challenges/t1-llm-app/resilient-json-extraction/
├── challenge.yaml          # 메타데이터, 실행 설정, 채점 기준 (필수)
├── README.md               # 수강생에게 보이는 브리핑 (필수)
├── starter/                # 수강생이 받는 시작 코드 (필수)
│   ├── solution.py
│   └── requirements.lock   # 정보용. 실제 패키지는 샌드박스 이미지에 고정
├── public/                 # 공개 테스트 데이터. 샌드박스에 마운트됨
│   └── cases.jsonl
├── hidden/                 # 숨겨진 테스트 데이터. 채점기에만 마운트됨 (필수)
│   └── cases.jsonl
├── harness/                # 샌드박스 안에서 수강생 코드를 호출하는 실행기 (필수)
│   └── run.py
├── sim/                    # 시뮬레이터 설정
│   └── llm.yaml
├── grader/                 # 채점 코드 (필수)
│   └── grade.py
├── hints/                  # 단계별 힌트
│   ├── 1.md
│   ├── 2.md
│   └── 3.md
└── reference/              # 모범 답안. 배포 시 제외. 과제 검증에만 사용 (필수)
    └── solution.py
```

## 2. challenge.yaml 스키마

```yaml
schema_version: 1
id: t1-resilient-json-extraction
version: 1.0.0
track: t1-llm-app
title: "불안정한 LLM에서 안정적으로 JSON 추출하기"
summary: "가끔 깨진 JSON과 오류를 내는 LLM API로 고객 문의를 구조화하세요."
difficulty: intermediate          # beginner | intermediate | advanced
est_minutes: 45
skills:                           # 역량 지도 연결 (04-curriculum.md)
  - t1.structured-output
  - t1.error-handling
  - t1.cost-awareness
prerequisites: [t1-first-llm-call]

runtime:
  image: gym-python-llm:2026.12    # 트랙별 샌드박스 이미지 (버전 고정)
  entrypoint: ["python", "/harness/run.py"]
  timeout_seconds: 90
  cpu: 1
  memory_mb: 1024
  editable_files: [solution.py]    # 수강생이 수정할 수 있는 파일

simulators:
  - kind: llm
    config: sim/llm.yaml
    env:                            # 샌드박스에 주입되는 환경변수
      OPENAI_BASE_URL: "http://sim-llm:8080/v1"
      OPENAI_API_KEY: "sk-sim-not-a-real-key"
      ANTHROPIC_BASE_URL: "http://sim-llm:8080"
      ANTHROPIC_API_KEY: "sk-ant-sim-not-a-real-key"

grading:
  pass_threshold: 70               # 100점 만점 중 통과 기준
  metrics:                          # 브리핑에 공개되는 채점 기준
    - id: accuracy
      title: "추출 정확도"
      weight: 50
    - id: reliability
      title: "오류 상황에서의 성공률"
      weight: 30
    - id: cost
      title: "비용 효율 (토큰 사용량)"
      weight: 20
  limits:
    max_submissions_per_hour: 10
```

## 3. 실행 순서

```
1. 러너가 sim/ 설정으로 시뮬레이터를 띄운다 (시드 = hash(과제 버전, 실행 종류))
2. 샌드박스 마운트
   /workspace  ← 수강생 코드 (editable_files + starter의 나머지 파일)
   /harness    ← harness/ (읽기 전용)
   /data       ← 실행: public/, 제출: hidden/의 "입력 부분만" (읽기 전용)
   /output     ← 쓰기 가능, 하네스가 결과를 쓰는 곳
3. 하네스가 수강생 코드를 import해 케이스마다 호출하고 /output/results.jsonl에 기록
4. 러너가 시뮬레이터 트레이스를 /output/trace.jsonl로 수집
5. 채점기 컨테이너 마운트
   /output     ← 수강생 출력물 (읽기 전용)
   /expected   ← hidden/의 정답 부분 (읽기 전용)
6. 채점기가 /result/result.json 작성
```

**입력과 정답의 분리**: 숨겨진 테스트 파일은 `input`과 `expected`로 나뉜다. 러너가 이를 분리해서 입력만 샌드박스에 넘긴다. 정답은 채점기만 본다.

```jsonl
{"id": "h-001", "input": {"message": "주문번호 A-1234 환불해 주세요. 010-..."}, "expected": {"intent": "refund", "order_id": "A-1234"}}
```

## 4. 채점 결과 형식 (result.json)

모든 채점기는 이 형식으로 출력한다. 플랫폼은 이것만 보고 화면을 그린다.

```json
{
  "schema_version": 1,
  "score": 82.5,
  "max_score": 100,
  "passed": true,
  "metrics": [
    {"id": "accuracy",    "score": 45.0, "max": 50, "value": 0.90, "detail": "45/50 케이스 정확"},
    {"id": "reliability", "score": 27.0, "max": 30, "value": 0.90, "detail": "장애 주입 20건 중 18건 복구"},
    {"id": "cost",        "score": 10.5, "max": 20, "value": 41200, "unit": "tokens", "detail": "기준 대비 1.6배 사용"}
  ],
  "cases": [
    {"id": "h-007", "status": "fail", "visible": true,
     "reason": "order_id 누락", "trace_ref": "call-0031"},
    {"id": "h-019", "status": "fail", "visible": false}
  ],
  "feedback": [
    "429 응답에서 Retry-After 헤더를 무시하고 즉시 재시도한 호출이 6건 있습니다.",
    "출력이 잘렸을 때(finish_reason=length) 재요청하지 않았습니다."
  ]
}
```

- `visible: false` 케이스는 실패 사실만 알리고 입력은 보여주지 않는다 (정답 유출 방지).
- `feedback`은 트레이스 분석에서 나온 구체적 행동 피드백이다. 이게 학습 효과의 핵심이다.

## 5. challenge-sdk가 제공하는 것

과제 제작자가 반복 작업을 하지 않도록 공통 도구를 제공한다.

| 모듈 | 기능 |
|---|---|
| `gym.harness` | 케이스 로드, 타임아웃 처리, 예외 기록, 결과 기록 |
| `gym.grading` | 결과 JSON 작성, 가중치 합산, 지표별 점수 곡선 헬퍼 |
| `gym.trace` | 트레이스 읽기와 질의 (예: "429 이후 대기 없이 재시도한 호출") |
| `gym.compare` | JSON 필드 비교, 수치 허용 오차, 문자열 정규화 |
| `gym-cli validate` | 패키지 구조와 스키마 검증 |
| `gym-cli test` | 로컬에서 실제 러너와 같은 방식으로 실행 |
| `gym-cli verify` | 아래 품질 검증 실행 |

## 6. 과제 품질 검증 (배포 전 필수)

`gym-cli verify`가 다음을 자동 확인한다. 하나라도 실패하면 배포할 수 없다.

| 검사 | 기준 |
|---|---|
| 모범 답안 | `reference/`가 `pass_threshold` 이상, 권장 90점 이상 |
| 시작 코드 | `starter/`는 통과하면 안 됨 (과제가 너무 쉬운지 확인) |
| 결정성 | 같은 답안을 3번 채점해 점수가 완전히 같음 |
| 변별력 | 미리 준비한 "흔한 오답" 몇 개가 각각 예상 지표에서 감점됨 |
| 시간 | 모범 답안 실행이 `timeout_seconds`의 50% 이내 |
| 유출 | 샌드박스 마운트에 `expected` 데이터가 없음 |

## 7. 버전 관리

- 시맨틱 버전: 채점 기준이 바뀌면 메이저, 테스트 추가나 문구 수정은 마이너/패치.
- 메이저 버전이 바뀌면 이전 점수는 "이전 버전 기준"으로 표시하고 진도는 유지한다.
- 배포된 패키지는 불변이다. 수정하면 새 버전을 만든다.
