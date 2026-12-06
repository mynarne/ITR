# ITR 실사용 준비 인수인계

## 현재 상태 · 2026-12-06 KST

| 항목 | 확인 결과 |
| --- | --- |
| 배포 소스 | `mynarne/ITR`의 `main`에 1.0.0-rc.6을 반영했다. 기능 변경과 PDF 수정까지 포함한 기준 커밋은 [`cadbae2`](https://github.com/mynarne/ITR/commit/cadbae25bfede0d56004fc0cc0a2bb421911094c)다. 로컬 `itr/readiness`의 `d5bbeab`와 Git 트리 SHA가 같다. |
| 완료 기능 | 간결한 명세에서 `prepare`로 계획 생성, `inspect`로 검사별 준비 상태 확인, `verify --require-pass`로 봉인과 기술 통과 확인, 오프라인 한국어·영어 보고서와 언어 전환, 기존 한국어 PDF 출력까지 검증했다. |
| ITR 자체 검사 | 통과 2건, 실패·차단·미실행 각각 0건이다. 프로젝트 회귀 14개와 진행 관찰, 합성 회귀를 확인했다. 보존한 한·영 보고서와 봉인 원본은 정리 후 다시 검증했다. |
| GitHub Actions | [기능 배포 기준 CI](https://github.com/mynarne/ITR/actions/runs/47525336587)의 작업 7개가 모두 통과했다. Ubuntu, Windows, macOS의 Python 회귀와 PDF·보고서·리플레이 검사가 포함된다. |
| 남은 작업 | Codex 자동 스킬 등록은 설치 권한이 있는 환경에서 확인해야 한다. 저장소의 `SKILL.md`를 직접 지정하는 흐름과 CLI는 사용할 수 있다. 외부 프로젝트의 차단 6건은 해당 프로젝트 검증 기록에 있다. |

### 정리 및 보존

- 작업 소유 임시 경로 49개를 삭제했다. 여기에는 검증용 복제본, 합성 입력 사본, 중복 보고서와 작업 전용 캐시가 포함된다. 기존 후보 ZIP 3개는 휴지통으로 옮겼다. 이번 ITR 작업에서 다운로드한 검증 파일과 당시 Rust 설치 아카이브는 다운로드 폴더에 남아 있지 않음을 확인했다.
- 로컬 최종 ITR 보고서 `reports/report.html`과 `report.md`, `report.en.md`는 저장소와 같은 상위 폴더의 `.itr-selfcheck-rc6.tfECm1`에 보존했다. 이 폴더의 `runs/round-0001/attempt-0001/record.json`과 증거가 기준 원본이다. 원본 SHA-256은 `600ac8a4117bc00104033d1b79406d53a42edd46d9902231d0aa491b839fa090`이다.
- 외부 적용 검증의 최종 보고서와 봉인 기록은 별도 검증 폴더에 보존했다. 로컬 보고서와 증거 폴더는 Git 배포에 포함하지 않았다.

### 재개 지점

1. 이 문서와 [작업 계획](../03-workplan.md)을 읽고 `git status --short --branch`, `git log -1 --oneline` 및 원격 `main`을 대조한다. 이 인수인계 변경은 기능 기준 이후의 문서 갱신이다.
2. 자체 검사부터 다시 할 때는 `python3 -B tools/project.py inspect --workspace . --plan examples/itr-selfcheck.json`으로 시작한다. [한국어 실행 안내](../../README.ko.md#처음-한-번-실행하기)에 따라 승인 지문으로 새 저장소에서 실행한 다음 `verify --require-pass`를 확인한다.
3. 보존한 출력은 `python3 -B qa/check_views.py RECORD REPORT_DIR`로 검사한다. CLI 회귀는 `python3 -B qa/check_project.py`, `python3 -B qa/check_progress.py`, `python3 -B tools/check_itr.py`를 실행한다.

## 초기 기준과 로컬 이력

- 초기 원격 기준 커밋은 `a8891f6ae463ed24d71f3824d146b36f29ab965e`였다. 직접 Git 접속의 DNS 오류로 커넥터에서 원격을 조회했다. Git blob SHA-1과 원본 배포 매니페스트를 확인해 독립 Git 스냅샷을 만들었다. 원격 갱신은 기존 `main` 이력을 연결하며 로컬 작업 트리와 같은 Git 트리인지 대조한다.
- 로컬 브랜치는 `itr/readiness`, 기준 스냅샷 커밋은 `7ff1fb2`다. 원격 이력과 다른 독립 브랜치다. 재개 시 이 문서, [작업 계획](../03-workplan.md), `git status --short --branch`, `git log -1 --oneline`을 읽는다.
- 변경 파일은 `SKILL.md`, 양국어 README, `VERSION`, `docs/architecture.ko.md`, `tools/project.py`, `tools/project_verify.py`, `tools/itr_store.py`, `views/render.py`, `examples/itr-selfcheck.json`, `qa/check_project.py`, `qa/check_release.py`, `MANIFEST.sha256` 및 `_docs/`의 목표·설계·인수인계 문서다.

## RC.4 완료 및 실동작 확인

macOS arm64, Python 3.9.6과 3.12.14에서 2026-12-05 KST 기준으로 확인했다.

| 목표 | 확인 결과 |
| --- | --- |
| G1 · 첫 실행 | 분리된 작업 경로에서 재고 예제를 검사했다. 1차 통과 2건, 2차 통과 2건과 실패 1건을 봉인하고 MD·HTML 보고서를 생성했다. 재고 수량 0의 기대값은 `empty`, 실제 출력은 `low`였다. RC.4 자체 계획의 입력 계약과 실행기 회귀 검사 각 1건도 통과했다. |
| G1 · 기존 프로젝트 | 배포 패키지 밖의 실제 프로젝트 리비전을 별도 복제했다. Node 경로를 계획에 명시했으며 최초 2건이 통과했다. 인수인계 검사의 오래된 통과 문구는 기존 요구사항과 실제 검사 범위를 대조하고 새 정정 시도에서 해결했다. 최종 3건 통과 및 능력 미지원 9건 차단을 모두 검증했고 원본 시도를 보존했다. |
| G2 · 판정과 봉인 | `verify`는 실패 기록에서 무결성 검증 성공·기술 실패·인수 승인 상태를 각각 출력한다. 기본 종료 0, 기술 게이트 옵션 종료 3, 손상 기록 종료 2를 확인했다. 완료 표식이 없거나 기록 해시와 다르면 출력 폴더가 생기기 전에 종료 2다. |
| G3 · 스킬과 화면 | SKILL.md의 YAML과 상대 링크를 검증했다. Safari에서 동봉 리플레이의 모션 줄이기, 끝으로 이동, 실패 카드와 근거 표시를 확인했다. Node 리플레이·진행 화면 검사를 통과했다. |
| G4 · 회귀와 호환성 | Python 두 버전에서 프로젝트 회귀 13개 항목, 진행 관찰기와 합성 회귀를 통과했다. 동봉 레거시 기록 7건의 봉인 검증과 보고서 검사를 확인했다. |

## RC.4 재현 기록

- `python3 -B qa/check_project.py`, `python3 -B qa/check_progress.py`, `python3 -B tools/check_itr.py`
- `python3 -B qa/check_views.py examples/runs/round-0001/attempt-0001/record.json examples/preview`
- `node qa/check_replay.cjs examples/preview/replay.html`, `node qa/check_progress_dom.cjs views/progress.html examples/runs/round-0001/attempt-0001/record.json`
- [한국어 실행 안내](../../README.ko.md#처음-한-번-실행하기)의 예제 계획과 자체 계획을 각자 새 저장소에서 실행한다.
- 당시 `qa/check_release.py --zip`으로 소스, 매니페스트, 패키지 바이트를 대조했다.

## RC.4 당시 차단 및 미검증

- Aside 데몬 연결, Codex 앱 서버의 스킬 검색, 사용자 스킬 폴더 쓰기는 현재 실행 권한에서 EPERM으로 차단됐다. 경로를 지정해 SKILL.md를 읽는 흐름과 표준 CLI는 사용할 수 있다. PyYAML 부재로 Skill Creator의 검사기 대신 YAML 파서와 상대 링크 검사로 검증했다.
- RC.4의 Windows·Linux 동작, Chromium 및 모바일 레이아웃, 실기기, 독립 에이전트 세션, 새 PDF 생성은 이번 검증에서 실행하지 않았다. 동봉 PDF의 13개 A4 페이지 메타데이터는 읽었다.
- 원격 반영과 배포는 승인된 별도 절차로 진행한다. 원격 계보에서 변경을 이어가려면 먼저 원격 기준 커밋을 가져오고 로컬 스냅샷 이후의 변경을 적용한다.

## RC.5 착수 기록

기준 `9f2e4b6`에서 G5–G6을 추가했다. 설계에 따라 간결한 계획 작성과 사전 진단을 구현하고 기존 외부 프로젝트에서 재검증한다.

## RC.5 완료 및 남은 차단

- 기준은 RC.4의 `9f2e4b6`이며 브랜치는 `itr/readiness`다. 작업 재개 시 `git status --short --branch`, `git log -1 --oneline`과 [새 계획 작성](../../README.ko.md#내-프로젝트-연결)을 확인한다.
- `tools/project.py`에 `prepare`를 추가하고, `tools/project_plan.py`에 간결한 명세 작성, 명시적 실행기 경로 탐색, 검사별 사전 진단을 구현했다. `qa/check_project.py`, `examples/project/compact.json`, `qa/check_release.py`, `MANIFEST.sha256`, `VERSION`, `examples/itr-selfcheck.json`, 스킬·양언어 안내·`_docs/`를 갱신했다.
- 간결한 재고 명세의 로컬 검사 2건을 새 계획에서 실행했고 증거와 봉인을 확인했다. 동일 계획의 바이트·지문 보존, 기존 파일 덮어쓰기 거부, 실행 파일 미탐지와 선행 검사 차단, 탐색 후 새 승인값을 프로젝트 회귀에서 확인했다.
- 실제 프로젝트를 별도 스냅샷에서 다시 검사했다. 제어 계약, GLB 처리, 인수인계 3건이 통과했다. 실행 경로를 자동으로 고정했으며 기존 차단 9건의 기준도 유지했다. 별도 제품 Node 회귀는 19건 통과했다.
- Aside의 실제 건축 장면·제원과 GLB 입력 폼 열림을 관찰했다. 브라우저 창 변경 및 입력 오류로 로드 이후 네 가지 전체 인수 시나리오는 완료하지 못했다. 네 브라우저 검사, 현장 실측, 실기기, Next.js 의존성, Rust 도구, 현장 인수의 9건은 차단 상태다. Next 빌드와 Cargo 검사 명령에서 실행 파일이 없음을 관찰했다.
- 프로젝트 회귀, 진행 관찰과 합성 회귀를 검증했다. 당시 후보 ZIP은 `qa/check_release.py --zip`으로 확인했다.

## RC.6 완료 및 검증

- 기준 커밋은 `4786c08`, 브랜치는 `itr/readiness`다. 이번 사용자의 이중언어 보고 및 다운로드 정리 요구는 G7–G8로 기록했다.
- `views/render.py`가 봉인 원본에서 한국어 `report.md`, 영어 `report.en.md`, 언어 전환 페이지 `report.html`을 출력한다. 번역 매핑은 기록 SHA-256과 일치해야 하며 원시 로그와 증거는 원문을 유지한다. `qa/check_views.py`로 두 보기의 원본 지문과 단계 합계, 숨김 상태를 확인했다. 이전 렌더러의 세 출력은 같은 원본에서 바이트가 일치했다.
- macOS에서 프로젝트 회귀 14개, 진행 및 합성 회귀, 실제 자체 검사 계획, 기존 화면 검사, 스킬 스키마 검증을 통과했다. Safari에서 동일 보고서 URL을 유지하며 한국어 → English → 한국어 전환과 판정 본문을 실제 확인했다.
- 외부 프로젝트의 같은 리비전으로 WebGL 장면 전후 비교, 도면 편집·측정·내보내기, GLB 가져오기·탐사·제거의 세 차단을 해소했다. 명령 기반 결과와 브라우저 실행 근거를 결합한 새 회차에서 6개 통과, 6개 차단을 봉인했다. 남은 항목은 보행·교통 전체 시나리오, 실세계 대조 자료, 터치 실기기, Next.js 의존성, Rust 실행, 현장 인수 검증이다.
- Rust 오프라인 공식 아카이브 해시를 대조하고 격리 경로에 설치했다. 실행 평가에서 코드 서명 하위 시스템 오류가 관찰됐고 컴파일러와 Cargo는 종료 137이었다. Next.js 빌드는 의존성이 없어 종료 127이었다.
- 변경 파일은 `views/render.py`, `qa/check_views.py`, `SKILL.md`, 한국어·영어 안내, `VERSION`, `examples/itr-selfcheck.json`, `MANIFEST.sha256`, `_docs/`다. 재개 시 로컬 브랜치와 새 보고서의 봉인 해시를 확인한다.
- 실제 브라우저 다운로드는 검증을 끝낸 뒤 작업 소유 파일만 정리한다. 최종 보고서와 봉인 원본, 근거 요약과 최초 다운로드 해시는 재현을 위해 유지한다.

## ITR 자체 배포 검증

- 기준은 로컬 `itr/readiness`의 `aba8607`과 GitHub `main`의 `a8891f6`이다. 사용자가 GitHub `main` 반영을 요청했다. 외부 프로젝트 검사는 ITR 배포 범위에서 제외하고 기존 기록을 보존한다.
- `python3 -B tools/project.py`의 자체 계획, `qa/check_project.py`, `qa/check_progress.py`, `tools/check_itr.py` 및 양언어 보고서와 배포 매니페스트를 확인한다. 양언어 전환은 RC.6 당시 Safari 실동작 기록을 사용한다. 이번에는 로컬 명령으로 검증한다.
- macOS에서 자체 계획을 새 저장소에 실행했다. 결과는 통과 2건, 실패·차단·미실행 0건이다. `verify --require-pass`와 두 언어 보고서 검사가 통과했다. 원본 SHA-256은 `600ac8a4117bc00104033d1b79406d53a42edd46d9902231d0aa491b839fa090`이다.
- Python 3.9.6과 3.12.14에서 프로젝트 회귀 14개, 진행 관찰, 합성 회귀를 각각 통과했다. Node의 리플레이와 진행 화면 검사는 DOM 모형으로 재실행했다. Windows·Linux 실환경은 로컬 재검증 범위 밖이다.
- GitHub `main`의 첫 RC.6 반영 커밋은 `584ae78`이다. 원격 CI에서 언어 인수가 누락된 한국어 PDF 표준 대응 호출을 발견했다. 기존 PDF 호출에 한국어를 명시했다. 로컬에서 실패·통과·차단·장문·표준 대응 PDF 프로필 5종, 동봉 PDF 13쪽, 자체 검사 한·영 보고서를 모두 재검증했다.
