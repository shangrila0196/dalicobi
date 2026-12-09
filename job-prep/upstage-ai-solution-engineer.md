# 업스테이지 · AI Solution Engineer (AI Pack partner success) 지원 준비

> 공고: https://www.wanted.co.kr/wd/364631 (`wntd.co/21838340`은 이 공고로 가는 **추천인 링크**입니다. 추천인/지원자 각각 50만원 보상이 있어서, 추천 받은 분이 있다면 그 링크로 지원하는 게 좋습니다.)
> 확인일: 2026-12-09 · 게시일 2026-11-02 · 마감: 상시 · 상태: active

---

## 1. 공고 핵심 요약

| 항목 | 내용 |
|---|---|
| 회사 | 업스테이지 (LLM "Solar", Document AI) |
| 포지션 | AI Solution Engineer – AI Pack reliability & partner success |
| 근무지 | 서울 강남구 테헤란로7길 22 (한국과학기술회관 2관). 복지 항목은 "Anywhere On Earth But Together"로 원격 근무를 지원 |
| 경력 | **7년 이상** (시스템/DevOps/솔루션·인프라 아키텍트/QA/기술지원 엔지니어) |
| 직군 태그 | 시스템·네트워크 관리자, DevOps/시스템 관리자, QA·테스트 엔지니어 |
| 우대 언어 | 영어 |
| 전형 | 서류 → **과제 테스트** → 기술 인터뷰 1·2차 → 컬처 인터뷰 → 최종 인터뷰 → (레퍼런스 체크) |

**한 줄 해석:** 온프레미스용 풀스택 AI 솔루션인 "AI Pack"을 **빌드·검증·릴리스 자동화**(CI/CD, 이기종 HW 호환성 테스트, BMT)하고, **파트너사가 혼자 딜리버리할 수 있도록** 문서·교육·트러블슈팅을 맡는 자리입니다. DevOps/SRE와 Solutions Engineer를 합친 역할입니다.

### 주요업무 (원문 요약)
1. AI Pack 패키징·테스트 자동화: 빌드/검증/릴리스 CI/CD, 이기종 하드웨어·인프라 호환성 검증 체계
2. 제품 벤치마킹·안정성 검증: 성능/부하/안정성 BMT, 데이터 기반 고객 맞춤 아키텍처 가이드
3. 파트너 엔지니어링: 기술 교육 프로그램 설계·운영, 아키텍처 가이드·운영 매뉴얼 자산화, 파트너 아키텍처 컨설팅
4. 요구사항 분석·제품 피드백 루프: 현장 요구사항을 구조화해 제품팀에 전달하고, 업데이트를 파트너에게 공유·검증
5. 트러블슈팅·기술 지원: 아키텍처/인프라 레이어 이슈 대응, 반복되는 병목은 자동화 도구·제품 개선으로 해결
6. 딜리버리 라이프사이클: 패키징·배포·업데이트 전반 고도화

---

## 2. 자격요건 대비 적합도 (dalicobi 레포 기준)

✅ 레포로 증명 가능 · 🟡 일부 증명 또는 경력으로 보완 필요 · ❌ 레포에 근거 없음, 경력으로 채우거나 보강 필요

| 자격요건 / 우대사항 | 판정 | 근거 / 보완 방법 |
|---|---|---|
| Linux/Unix 이해, Python·Bash 자동화 도구 개발 | ✅ | Python Slack 봇 전체, `crawl-cron.sh`·`lastpost.sh`(cron, venv, 로그 리다이렉션, MySQL CLI 쿼리 생성) |
| **AI Agent 활용 업무 자동화** | 🟡 | 레포에는 근거가 없습니다. Claude Code 같은 에이전트로 개발·운영한 경험이 있다면 구체적으로 적으세요. 아래 4-A에서 LLM 분류기를 붙이면 바로 증명됩니다 |
| Docker, Network/Storage, **Kubernetes 배포·운영·트러블슈팅** | ❌ | 레포에는 컨테이너나 k8s가 없습니다. 실무 경험이 있다면 이력서에서 앞세우고, 없다면 4-B로 보강하세요 |
| HTTP, JSON, 웹 보안, OAuth | 🟡 | Slack OAuth 토큰·Socket Mode, Google 서비스 계정 인증(gspread), HTTP 크롤링, CDN `config.json` 검증. OAuth 2.0 플로우는 말로 설명할 수 있게 준비하세요 |
| 기술 커뮤니케이션·문서화 | 🟡 | `/도움말`, App Home UI처럼 비개발자도 쓰는 도구를 만든 점은 좋은 근거입니다. 다만 README가 없으니 추가하세요(4-D) |
| 새 기술 빠른 학습 + Ownership | ✅ | 문제 정의(게시판 장애 제보·서버 다운 늦은 인지)부터 운영 도구까지 혼자 만든 사례 |
| **7년 이상** 시스템/DevOps/QA/기술지원 경력 | ❓ | 필수 조건입니다. 연차를 확인해 주세요 |
| **Prometheus, Grafana 모니터링 스택** | 🟡 | 직접 만든 TCP 헬스체크 모니터(83개 서버, 재알림, 점검 모드)가 있습니다. `/metrics` exporter와 Grafana 대시보드를 붙이면 ✅가 됩니다(4-C) |
| (우대) NVIDIA GPU/CUDA 서빙·최적화 | ❌ | 경험이 없으면 vLLM/Triton, `nvidia-smi`, DCGM exporter 개념 정도는 학습하세요 |
| (우대) Helm, ArgoCD GitOps, k8s CI/CD | ❌ | 4-B |
| (우대) 금융·제조·공공 온프레미스/**폐쇄망** 구축 | ❓ | 실무 경험이 있으면 가장 강한 카드입니다. 에어갭 배포(이미지 미러링, 오프라인 패키지)를 이야기할 수 있게 준비하세요 |
| (우대) RDBMS/NoSQL 설계·운영 | 🟡 | MySQL `posts` 테이블, 발송 상태 플래그, 백필 스크립트 |
| (우대) 비즈니스 영어 | ❓ | 영어 자기소개 1분, 영문 기술 문서 샘플을 준비하세요 |

### 이 경험을 이 포지션 언어로 바꾸면

| dalicobi에서 한 일 | 공고 업무와의 연결 |
|---|---|
| `config_checker`: PC/iOS/AOS 3개 플랫폼 CDN `config.json`을 버전별로 탐색해 `server_type == "Real"` 검증 | **멀티 플랫폼 릴리스 검증 자동화**, 이기종 환경 호환성 검증과 같은 사고방식 |
| `monitor.py`: 83개 서버 TCP 헬스체크, 다운 지속 재알림, 점검 모드(자동 재개), CSV 변경 핫리로드, 정기 보고 | **가용성·관찰가능성**, 운영 중 설정 변경 반영 |
| 게시판 크롤러와 장애 키워드 매칭으로 유저 제보 실시간 알림, DB 적재, 백필 | **현장 이슈를 구조화해 제품팀에 전달하는 피드백 루프** |
| `/헬스체크`, `/점검`, `/서버리스트`, `/링크`(구글 시트), App Home 버튼 | 비개발 운영자가 혼자 쓰게 만든 도구로, 파트너의 독립 운영을 돕는 일과 같은 방향 |
| 관리자 권한 체크(`check_admin_access`), 로그 로테이션(300MB×5), `.env` 비밀 분리 | 보안·운영 기본기 |

---

## 3. 이력서 bullet 초안

> `[ ]` 안은 실제 수치로 바꾸세요. **회사·게임 이름이 드러나는 부분(도메인, 채널명)은 재직사 보안 정책을 확인하고 쓰세요.**

**운영 자동화 플랫폼 "달이코비" 단독 설계·개발·운영** (Python, Slack Bolt, MySQL, Google Sheets API, Linux cron)
- 83개 게임 서버 엔드포인트의 TCP 헬스체크 모니터를 구축. 10초 주기 체크, 다운 지속 재알림, 예약/수동 점검 모드, 대상 목록 핫리로드를 갖춰 장애 인지 시간을 `[수동 확인 N분 → 10초 이내]`로 단축
- PC/iOS/AOS 3개 플랫폼의 CDN 클라이언트 설정(`config.json`)을 버전별로 자동 탐색해 운영 환경(Real) 여부를 검증하는 릴리스 체크를 자동화하여 잘못된 환경 배포를 `[N건]` 사전 차단
- 공식 포럼을 크롤링해 MySQL에 적재하고, 장애 키워드(접속/튕김/결제 등) 매칭 글을 실시간 Slack 알림으로 전달하는 유저 이슈 피드백 루프를 구축. `[N건/월]` 이슈를 조기 감지
- 슬래시 커맨드 10여 종과 App Home UI로 비개발 운영 인원 `[N명]`이 직접 상태를 조회하고 점검을 설정할 수 있게 함

(4장 보강을 마치면 다음 항목을 추가)
- Docker 컨테이너화, Helm 차트, ArgoCD GitOps 배포 구성. GitHub Actions로 테스트·이미지 빌드 자동화
- Prometheus exporter와 Grafana 대시보드로 헬스체크 지표를 관찰 가능하게 만듦
- LLM(Upstage Solar API) 기반 게시글 이슈 분류를 도입해 키워드 매칭의 오탐·미탐을 `[N%]` 개선

---

## 4. 지원 전 레포 보강 계획 (갭 메우기, 우선순위 순)

| # | 작업 | 메우는 요건 | 예상 소요 |
|---|---|---|---|
| A | **LLM 이슈 분류기**: `ALERT_KEYWORDS` 단순 매칭에 **Upstage Solar API** 분류(장애/결제/버그/일반 + 심각도)를 더하고, 결과를 Slack 알림에 표시 | AI Agent 업무 자동화, 회사 제품 이해도 | 반나절 |
| B | **Dockerfile, k8s manifest, Helm chart, ArgoCD Application 예시**. 봇 1 Deployment와 크롤러 CronJob 구성 | Docker/K8s/Helm/GitOps | 1~2일 |
| C | **Prometheus exporter**(`target_up{host,port}`, `check_latency_seconds`) 추가, Grafana 대시보드 JSON, docker-compose로 원클릭 데모 | Prometheus/Grafana, 관찰가능성 | 반나절~1일 |
| D | **README**(아키텍처 다이어그램, 운영 매뉴얼, 트러블슈팅 가이드)와 `requirements.txt` | 문서화 역량. 이 포지션의 핵심 산출물 | 반나절 |
| E | 코드 정리: `crawl.py`/`crawl_keyword.py` 중복 통합, `monitor.py`에 두 번 정의된 `handle_server_list_command` 정리, `/root/app/...` 하드코딩 경로를 환경변수로 교체, 간단한 pytest와 GitHub Actions | CI/CD, 엔지니어링 품질 | 반나절 |

> 서류 단계에서 레포 링크를 낸다면 **D와 E가 최소 조건**입니다. 면접관이 가장 먼저 보는 게 README와 코드 정리 상태이기 때문입니다.

---

## 5. 지원동기 / 자기소개 초안

> 업스테이지 AI Pack이 다양한 고객 현장에서 안정적으로 동작하려면, 모델 성능만큼 **빌드·검증·배포의 반복 가능성**과 **파트너가 혼자 운영할 수 있게 하는 문서와 도구**가 중요하다고 생각합니다.
>
> 저는 `[현 직무/연차]` 동안 `[주요 경력 한 줄]`을 해 왔고, 최근에는 게임 서비스 운영팀의 불편을 직접 정의하고 해결하는 자동화 플랫폼을 혼자 설계·운영했습니다. 83개 서버 헬스체크, 멀티 플랫폼 클라이언트 설정 검증, 유저 커뮤니티 장애 제보 감지를 Slack 하나로 묶어, 개발자가 아닌 운영 인원도 스스로 상태를 확인하고 점검을 제어할 수 있게 했습니다. 현장의 반복 문제를 도구로 없애고 다른 사람이 독립적으로 쓰게 만드는 일이 AI Pack 파트너 성공 업무와 같은 결이라고 봅니다.
>
> 입사 후에는 `[K8s/폐쇄망/BMT 등 본인 강점]`을 바탕으로 AI Pack 릴리스 검증 파이프라인과 파트너용 운영 가이드를 빠르게 자산화하고, 파트너 현장 피드백을 제품팀이 바로 쓸 수 있는 형태로 연결하겠습니다.

---

## 6. 과제 테스트 · 기술 인터뷰 대비

### 과제 테스트 예상 유형
- 간단한 AI 서빙 앱(FastAPI 또는 vLLM)을 **Helm 차트로 패키징**하고 values로 GPU/CPU 환경을 전환
- 배포 검증 스크립트 작성: 헬스체크, 스모크 테스트, 부하 테스트(locust/k6)와 결과 리포트
- 장애 시나리오 트러블슈팅: Pod CrashLoopBackOff, ImagePullBackOff(폐쇄망 레지스트리), OOMKilled, PVC Pending
- 파트너용 설치 가이드 문서 작성

### 기술 질문 예상
- **K8s:** Deployment/StatefulSet/DaemonSet 차이, Probe 설계(liveness와 readiness), 리소스 request/limit, GPU 스케줄링(NVIDIA device plugin, node selector/taint)
- **폐쇄망 배포:** 이미지 미러링(`skopeo`, Harbor), Helm 차트와 의존성 오프라인 번들, 인증서·DNS 이슈
- **GitOps:** ArgoCD sync/self-heal, 환경별 values 분리, 롤백 전략
- **관찰가능성:** Prometheus pull 모델, exporter, PromQL(`rate`, `histogram_quantile`), 알람 피로도를 줄인 경험(→ dalicobi 재알림·점검 모드 설계 이야기)
- **LLM 서빙:** 토큰 처리량과 지연(TTFT), 배칭, KV cache, 양자화. BMT에서 볼 지표
- **웹/보안:** OAuth 2.0 Authorization Code + PKCE, Client Credentials, JWT 검증, TLS 종료 위치
- **dalicobi 심층 질문 대비:** 왜 TCP 체크인가(HTTP 체크와의 트레이드오프), 봇이 죽으면 누가 감시하는가(SPOF), 크롤러 중복 저장 방지, 키워드 오탐 처리, 멀티스레드 상태 공유의 안전성

### 컬처 인터뷰
- 업스테이지 비전 "Making AI Beneficial", AI Pack과 Document Parse, Solar 제품군을 미리 써 보고 가기(Solar API 무료 크레딧으로 4-A 구현)
- "고객/파트너 현장 문제를 끝까지 해결한 경험" STAR 사례 2개 준비

---

## 7. 체크리스트

- [ ] 경력 7년 이상 요건 충족 여부 확인
- [ ] 이력서 `[ ]` 수치 채우기, 재직사 보안상 공개 가능한 범위 확인
- [ ] 레포 보강 D, E (최소) → A, C → B
- [ ] 레포 공개 전 정리: Slack 채널명·관리자 User ID·Google Sheet ID·사내 도메인이 커밋되어 있음. 공개 레포로 링크하려면 이 값을 환경변수로 빼고 **git 히스토리까지 정리**하거나 새 레포로 옮기기
- [ ] 영어 자기소개 1분, 영문 README
- [ ] 추천인 링크(`wntd.co/21838340`)로 지원
