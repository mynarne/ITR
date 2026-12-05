"""Render an ITR 1.0 record without modifying the source attempt. Python 3.9+."""
import argparse
import base64
import hashlib
import html
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "tools"))
from itr_store import sealed_digest

KST = timezone(timedelta(hours=9))
STAGES = {
    "unit": "단위", "integration": "통합", "system": "시스템",
    "intersystem": "시스템 간 통합", "acceptance": "인수 시나리오",
}
STATES = {
    "queued": "대기", "running": "실행 중", "passed": "통과",
    "failed": "실패", "blocked": "차단", "not_run": "미실행",
}
ROLES = {
    "bb_goal": "목표 충족", "bb_context": "사용 맥락", "bb_boundary": "경계 조건",
    "wb_logic": "내부 로직", "wb_contract": "모듈 계약", "wb_config": "구성·설정",
    "runner": "실행기",
}
KINDS = {"goal": "제품 목표", "rule": "선택 스킬 규칙", "requirement": "프로젝트 요구사항"}
APPROVAL = {"not_requested": "요청 전", "pending": "승인 대기", "approved": "승인", "rejected": "반려"}
METHODS = {"inspection": "인스펙션", "execution": "실행 테스트"}
MODES = {"precision": "정밀", "delta": "일상 변경분"}
FINAL = ("passed", "failed", "blocked", "not_run")
TERMS = {"stages": STAGES, "states": STATES, "roles": ROLES, "kinds": KINDS,
         "approval": APPROVAL, "methods": METHODS,
         "modes": {key: value + " 모드" for key, value in MODES.items()}}
EN_TERMS = {
    "stages": dict(zip(STAGES, ("Unit", "Integration", "System", "System integration", "Acceptance"))),
    "states": dict(zip(STATES, ("Queued", "Running", "Passed", "Failed", "Blocked", "Not run"))),
    "roles": dict(zip(ROLES, ("Goal coverage", "Context of use", "Boundary conditions", "Internal logic",
                              "Module contracts", "Configuration", "Runner"))),
    "kinds": {"goal": "Product goal", "rule": "Selected skill rule", "requirement": "Project requirement"},
    "approval": {"not_requested": "Not requested", "pending": "Pending", "approved": "Approved", "rejected": "Rejected"},
    "methods": {"inspection": "Inspection", "execution": "Execution test"},
    "modes": {"precision": "Precision mode", "delta": "Change-focused mode"},
}
EN_SOURCE = {
    "제품 품질 모델": "Product quality model", "사용 품질 모델": "Quality-in-use model",
    "데이터 품질 모델": "Data quality model", "사용 품질 측정": "Quality-in-use measurement",
    "제품 품질 측정": "Product quality measurement", "품질 평가 프로세스": "Quality evaluation process",
    "사용성 평가 보고서 형식": "Usability evaluation reporting",
    "사용성 정의와 사용 맥락": "Usability definition and context of use", "상호작용 원칙": "Interaction principles",
    "정보 표시 원칙": "Information presentation principles", "시각적 정보 표시": "Visual information presentation",
    "소프트웨어 접근성": "Software accessibility", "인간 중심 설계": "Human-centred design",
    "테스트 개념": "Testing concepts", "테스트 프로세스": "Testing processes", "테스트 문서": "Test documentation",
    "테스트 설계 기법": "Test design techniques", "산출물 리뷰": "Work product reviews",
    "해시 대조 완료": "Hash verified", "원본 파일 없음": "Source file missing",
    "미리보기 없음 · 파일 위치, 인코딩 또는 해시 확인": "Preview unavailable. Check the path, encoding, and hash.",
    "기존 증거 · 실제 실행 인수 미기록": "Legacy evidence. Actual launch arguments were not recorded.",
    "실행 증거 버전 또는 인수 확인 필요": "Check the evidence version or launch arguments.",
    "승인된 검사를 등록했습니다.": "Approved check queued.",
    "승인된 로컬 명령의 작업 사본을 준비합니다.": "Preparing a copy for the approved local command.",
    "승인한 테스트 명령이 정상 종료했습니다.": "The approved test command completed successfully.",
    "승인한 테스트 명령이 실패를 보고했습니다.": "The approved test command reported a failure.",
    "승인된 실행 명령이 지정되지 않았습니다.": "No approved command was specified.",
    "고정된 계획의 선택 범위 밖.": "Outside the selected scope.",
    "제한 시간 초과.": "Time limit exceeded.",
    "테스트 명령이 검사를 건너뛰었습니다(77).": "The test command skipped the check (exit 77).",
    "종료 코드 0이지만 stdout에서 지정한 통과 증거 문구를 확인하지 못했습니다.":
        "The command exited with code 0. The required marker was absent from stdout.",
    "선택한 검사 기준의 기술 판정. 실패, 차단, 미실행, 통과의 순으로 집계.":
        "Verdict for the selected checks. Precedence is failed, blocked, not run, then passed.",
    "프로젝트 회귀": "Project regression", "동일 회차 재실행": "Retry in the same round",
}
EN_PREFIXES = {
    "필수 능력 미지원 · ": "Required capabilities unavailable · ",
    "선행 검사 미통과 · ": "Prerequisite checks did not pass · ",
    "실패 종료 코드 1을 관찰한 검사 · ": "Checks reporting exit code 1 · ",
    "같은 통과 조건과 입력으로 재검사 · ": "Recheck with the same input and pass conditions · ",
}


class Locale:
    def __init__(self, language, translations):
        self.english = language == "en"
        self.translations = translations or {}

    def label(self, korean, english):
        return english if self.english else korean

    def term(self, group, key):
        return (EN_TERMS if self.english else TERMS)[group][key]

    def status(self, key):
        return self.term("states", key)

    def run_number(self, entry):
        round_no, attempt = entry["round"], entry["attempt"]
        return self.label(f"{round_no}차 / 시도 {attempt}", f"Round {round_no} / Attempt {attempt}")

    def written(self, source):
        if not self.english:
            return source
        if source in self.translations:
            return self.translations[source]
        if source in EN_SOURCE:
            return EN_SOURCE[source]
        for prefix, english in EN_PREFIXES.items():
            if source.startswith(prefix):
                return english + source[len(prefix):]
        match = re.fullmatch(r"증거 (2\.[01]) · (프로세스 호출 전 차단|프로세스 호출 인수 기록)", source)
        if match:
            action = "Blocked before launch" if match[2] == "프로세스 호출 전 차단" else "Launch arguments recorded"
            return f"Evidence {match[1]} · {action}"
        return source


def local_time(value):
    if not value:
        return "—"
    date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if date.tzinfo is None:
        raise ValueError("시각에 UTC 오프셋이 필요합니다.")
    return date.astimezone(KST).strftime("%Y-%m-%d %H:%M:%S KST")


def unique_ids(values):
    return ", ".join(values) or "—"


def previews(record, directory):
    """Embed small verified local artifacts only. Preserve missing artifacts as such."""
    out = {}
    for item in record["evidence"]:
        entry = {}
        try:
            path = (directory / item["path"]).resolve()
            path.relative_to(directory)
            if Path(item["path"]).is_absolute() or path == directory or not path.is_file():
                raise ValueError("로컬 파일 경로 확인 필요")
            if path.stat().st_size > 1_048_576:
                raise ValueError("미리보기 한도 1 MiB 초과")
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError("SHA-256 불일치")
            if item["kind"] == "capture":
                mime = ("image/png" if data.startswith(b"\x89PNG\r\n\x1a\n") else
                        "image/jpeg" if data.startswith(b"\xff\xd8\xff") else "")
                if mime:
                    entry["image"] = "data:" + mime + ";base64," + base64.b64encode(data).decode()
            if not entry:
                snippet = data.decode("utf8")
                entry["text"] = snippet[:1800] + ("\n… (발췌)" if len(snippet) > 1800 else "")
            entry["status"] = "해시 대조 완료"
            extension = record.get("extensions", {})
            if extension.get("adapter") == "itr.local.project.v1":
                version = extension.get("evidence_schema_version")
                if version is None:
                    entry["launch_status"] = "기존 증거 · 실제 실행 인수 미기록"
                else:
                    capture = json.loads(data)
                    if (version not in ("2.0", "2.1") or capture.get("evidence_schema_version") != version
                            or "launch_argv" not in capture):
                        entry["launch_status"] = "실행 증거 버전 또는 인수 확인 필요"
                    elif capture["launch_argv"] is None:
                        entry["launch_status"] = f"증거 {version} · 프로세스 호출 전 차단"
                    else:
                        entry["launch_status"] = f"증거 {version} · 프로세스 호출 인수 기록"
        except (OSError, ValueError, UnicodeError) as exc:
            entry["status"] = ("원본 파일 없음" if isinstance(exc, FileNotFoundError)
                               else "미리보기 없음 · 파일 위치, 인코딩 또는 해시 확인")
        out[item["id"]] = entry
    return out


def load_catalog(record, folder):
    """The attempt's standards.json, only when it matches the digest bound by its approval."""
    try:
        approval = json.loads((folder / "approval.json").read_bytes())
        raw = (folder / "standards.json").read_bytes()
        bound = {k: v for k, v in approval.items() if k != "approval_sha256"}
        stable = hashlib.sha256(json.dumps(bound, sort_keys=True, ensure_ascii=False, allow_nan=False,
                                           separators=(",", ":")).encode("utf-8")).hexdigest()
        if not (stable == approval["approval_sha256"] == record.get("extensions", {}).get("approval_sha256")
                and hashlib.sha256(raw).hexdigest() == approval["standards_catalog_sha256"]):
            return None
        return {entry["ref"]: entry for entry in json.loads(raw)["standards"]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def standards_blocks(r, results, catalog, locale):
    """Coverage by purpose-based standard for plan 1.1 records."""
    checks = r["input"]["checks"]
    if not any("standards" in c for c in checks):
        return
    label, written = locale.label, locale.written

    def tagged(ref, item=None):
        return [c for c in checks for t in c.get("standards", [])
                if t["ref"] == ref and (item is None or item in t["items"])]

    def counts(found):
        total = Counter(results[c["id"]]["status"] for c in found)
        return [str(total[s]) for s in FINAL]

    states = [locale.status(s) for s in FINAL]
    selection = r.get("extensions", {}).get("standards", [])
    verified = catalog is not None
    catalog = catalog or {}
    yield "h2", label("표준 대응", "Standards coverage")
    headings = [label("표준", "Standard"), label("용도", "Purpose"), label("적용", "Applicability"),
                label("검사", "Checks"), *states]
    unknown = label("표준 목록 외", "Outside catalog") if verified else label("확인 필요", "Unverified")
    yield "table", (headings, [
        [s["edition"], written(catalog.get(s["edition"], {}).get("purpose", unknown)),
         label("적용", "Applied") if s["applied"] else label("미적용", "Excluded"),
         str(len(tagged(s["edition"]))), *counts(tagged(s["edition"]))] for s in selection
    ])
    for s in selection:
        if not s["applied"]:
            name = label("미적용", "Excluded")
            yield "p", f'{s["edition"]} {name} — {written(s["reason"])}'
    if not verified:
        yield "p", label(
            "표준 목록 확인 필요 — 시도의 standards.json이 승인 지문과 맞지 않아 항목별 대응을 표시하지 않는다.",
            "The saved standards catalog could not be verified against the approval digest. Item coverage is unavailable.",
        )
        return
    for s in selection:
        entry = catalog.get(s["edition"])
        if not s["applied"] or not entry or not entry["items"]:
            continue
        covered = [item for item in entry["items"] if tagged(s["edition"], item)]
        missing = [item for item in entry["items"] if item not in covered]
        name = label("항목", "Items") if entry.get("coverage") else label("사용한 항목", "Items used")
        yield "h3", f'{s["edition"]} · {written(entry["purpose"])} · {name} {len(covered)}/{len(entry["items"])}'
        yield "table", ([label("항목", "Item"), *states],
                        [[item, *counts(tagged(s["edition"], item))] for item in covered])
        if entry.get("coverage"):
            heading = label(f"검사 없는 항목 {len(missing)}개", f"Items without a check: {len(missing)}")
            yield "p", f'{heading} — ' + (", ".join(missing) if missing else label("없음", "None"))


def report_blocks(r, digest, media, catalog=None, language="ko", translations=None):
    locale = Locale(language, translations)
    label, written, status = locale.label, locale.written, locale.status
    inp = r["input"]
    checks = inp["checks"]
    results = {v["check_id"]: v for v in r["results"]}
    defects = r["defects"]
    approval = r["approval"]
    yield "h1", label("ITR 검증 보고서", "ITR Verification Report")
    yield "p", f'{written(inp["product"])} · {locale.run_number(r)} · {locale.term("modes", inp["mode"])}'
    if language == "en":
        yield "p", "English translations appear where supplied. The source wording remains available in the Korean view, and evidence excerpts retain their original text."
    yield "dl", [
        (label("실행", "Run"), r["run_id"]),
        (label("생성 시각", "Created"), local_time(r["created_at"])),
        (label("대상 리비전", "Revision"), inp["revision"]),
        (label("원본 SHA-256", "Record SHA-256"), digest),
        (label("통합 판정", "Technical verdict"), status(r["decision"]["status"])),
        (label("판정 사유", "Decision rationale"), written(r["decision"]["reason"])),
        (label("발주자·사용자 승인", "Stakeholder acceptance"), locale.term("approval", approval["status"])),
        (label("승인자 / 시각", "Approver / Time"), f'{approval.get("actor") or "—"} / {local_time(approval.get("at"))}'),
        (label("승인 범위 / 근거", "Acceptance scope / Evidence"),
         f'{written(approval.get("scope") or "—")} / {unique_ids(approval.get("evidence_ids", []))}'),
    ]
    if r["previous"]:
        prior = r["previous"]
        yield "h2", label("이전 실행과의 연결", "Previous attempt")
        yield "dl", [
            (label("연결", "Link"), f'{prior["type"]} · {prior["run_id"]} · {locale.run_number(prior)}'),
            (label("원본 / SHA-256", "Source / SHA-256"), f'{prior["record_path"]} / {prior["sha256"]}'),
            (label("이유", "Reason"), written(prior["reason"])),
        ]
    yield "h2", label("단계별 검사 결과", "Results by stage")
    rows = []
    for stage in STAGES:
        counts = Counter(results[c["id"]]["status"] for c in checks if c["stage"] == stage)
        if counts:
            rows.append([locale.term("stages", stage), *[str(counts[s]) for s in FINAL]])
    yield "table", ([label("단계", "Stage"), *[status(s) for s in FINAL]], rows)
    count = len({d["fingerprint"] for d in defects})
    yield "p", label(f"고유 결함 {count}건 · 동일한 fingerprint는 한 건으로 집계합니다.",
                     f"Unique defects: {count}. Each fingerprint counts once.")
    yield from standards_blocks(r, results, catalog, locale)
    yield "h2", label("고정한 기준", "Pinned criteria")
    for b in inp["baselines"]:
        yield "p", f'{b["id"]} · {locale.term("kinds", b["kind"])} · {b["version"]} — {written(b["text"])}'
    yield "h2", label("실행 환경", "Execution environment")
    yield "table", ([label("능력", "Capability"), label("가용 여부", "Availability")],
                    [[c["id"], label("가용", "Available") if c["available"] else label("미지원", "Unavailable")]
                     for c in inp["capabilities"]])
    yield "h2", label("검사별 판정", "Check verdicts")
    for c in checks:
        res = results[c["id"]]
        yield "h3", f'{c["id"]} · {written(c["title"])} · {status(res["status"])}'
        scope = " / ".join(locale.term(group, c[key]) for group, key in (
            ("stages", "stage"), ("roles", "role"), ("methods", "method")))
        yield "dl", [
            (label("단계 / 역할 / 방법", "Stage / Role / Method"), scope),
            (label("기준", "Criteria"), unique_ids(c["criteria"])),
            (label("통과 조건", "Pass condition"), written(c["pass_condition"])),
            (label("필요 능력", "Required capabilities"), unique_ids(c["requires"])),
            (label("선행 검사", "Prerequisite checks"), unique_ids(c.get("depends_on", []))),
            (label("관찰", "Observation"), written(res["detail"])),
            (label("증거", "Evidence"), unique_ids(res["evidence_ids"])),
            *([(label("적용 표준", "Applicable standards"),
                " / ".join(t["ref"] + (" · " + ", ".join(t["items"]) if t["items"] else "")
                           for t in c["standards"]))] if "standards" in c else []),
        ]
    yield "h2", label("결함과 회귀 검사", "Defects and regression checks")
    if not defects:
        yield "p", label("기록된 결함 0건", "No defects recorded")
    for d in defects:
        yield "h3", f'{d["id"]} · {written(d["observed"])}'
        yield "dl", [
            (label("같은 결함 식별값", "Defect fingerprint"), d["fingerprint"]),
            (label("관련 검사", "Related checks"), unique_ids(d["check_ids"])),
            (label("깨진 기준", "Unmet criteria"), unique_ids(d["baseline_ids"])),
            (label("근거", "Evidence"), unique_ids(d["evidence_ids"])),
            (label("확인된 원인", "Confirmed cause"), written(d["cause_confirmed"] or label("미확인", "Unconfirmed"))),
            (label("가설", "Hypothesis"), written(d["hypothesis"] or label("기록 없음", "None recorded"))),
            (label("최소 수정 방향", "Minimal fix"), written(d["minimal_fix"])),
            (label("다음 회귀 검사", "Regression check"), written(d["next_regression"])),
        ]
    yield "h2", label("독립 검토 기록", "Independent review records")
    if not r["reviews"]:
        yield "p", label("기록된 첫 판정 없음", "No initial verdict recorded")
    for rev in r["reviews"]:
        role, verdict = locale.term("roles", rev["role"]), status(rev["verdict"])
        yield "p", (f'{role} · {verdict} · {local_time(rev["sealed_at"])} · '
                    f'{label("검사", "Checks")} {unique_ids(rev["check_ids"])} · '
                    f'{label("증거", "Evidence")} {unique_ids(rev["evidence_ids"])}')
    yield "h2", label("증거 목록", "Evidence inventory")
    for e in r["evidence"]:
        preview = media[e["id"]]
        yield "h3", f'{e["id"]} · {e["check_id"]} · {e["kind"]}'
        yield "dl", [(label("경로", "Path"), e["path"]), ("SHA-256", e["sha256"]),
                     (label("미리보기", "Preview"), written(preview["status"]))]
        if "launch_status" in preview:
            yield "p", written(preview["launch_status"])
        if "text" in preview:
            yield "pre", preview["text"]
        if "image" in preview:
            yield "image", (e["id"], preview["image"])
    yield "h2", label("이벤트 이력", "Event history")
    for ev in r["events"]:
        yield "p", f'{ev["seq"]} · {local_time(ev["at"])} · {ev["check_id"]} · {status(ev["state"])} — {written(ev["message"])}'


def mdtext(value):
    return re.sub(r"([\\\x60*_{}\[\]()<>|#!~])", r"\\\1", str(value)).replace("\n", " ")


def markdown(blocks, language="ko"):
    parts = []
    for kind, value in blocks:
        if kind in ("h1", "h2", "h3"):
            parts.append("#" * int(kind[1]) + " " + mdtext(value))
        elif kind == "p":
            parts.append(mdtext(value))
        elif kind == "dl":
            parts.append("\n".join(f'- **{mdtext(k)}**　{mdtext(v)}' for k, v in value))
        elif kind == "table":
            head, rows = value
            parts.append("\n".join("| " + " | ".join(mdtext(x) for x in row) + " |" for row in [head, ["---"]*len(head), *rows]))
        elif kind == "pre":
            parts.append("\n".join("    " + line for line in value.splitlines()))
        else:
            name, ident = ("Capture", mdtext(value[0])) if language == "en" else ("캡처", mdtext(value[0]))
            parts.append(f"{name} {ident} · " + ("included in HTML" if language == "en" else "인쇄본 및 화면에 포함"))
    return "\n\n".join(parts) + "\n"


def html_body(blocks):
    esc = html.escape
    parts = []
    for kind, value in blocks:
        if kind in ("h1", "h2", "h3", "p", "pre"):
            parts.append(f'<{kind}>{esc(str(value))}</{kind}>')
        elif kind == "dl":
            parts.append("<dl>" + "".join(f"<dt>{esc(k)}</dt><dd>{esc(str(v))}</dd>" for k, v in value) + "</dl>")
        elif kind == "table":
            head, rows = value
            parts.append("<table><thead><tr>" + "".join(f"<th>{esc(c)}</th>" for c in head) + "</tr></thead><tbody>")
            parts.extend("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>" for row in rows)
            parts.append("</tbody></table>")
        else:
            parts.append(f'<img alt="{esc(value[0])}" src="{value[1]}">')
    return "\n".join(parts)


REPORT_STYLE = """@page{size:A4;margin:16mm 16mm 19mm}*{box-sizing:border-box}
body{max-width:180mm;margin:auto;color:#172b27;font:10pt/1.5 'Noto Sans CJK KR','Malgun Gothic',sans-serif;overflow-wrap:anywhere}
h1{font-size:30pt;letter-spacing:-.05em;margin:0;border-bottom:2pt solid #19473e}
h2{margin:1.5em 0 .4em;font-size:16pt;color:#174d40;border-bottom:1pt solid #ccd6ce}
h3{font-size:11pt;margin:1em 0 .25em}h1,h2,h3{break-after:avoid}p{margin:.5em 0}
dl{margin:0}dt{font-weight:700;color:#4a6057}dd{margin:0 0 .25em}
table{border-collapse:collapse;width:100%;margin:.5em 0}td,th{text-align:left;padding:3pt;border-bottom:.6pt solid #b9c4bc}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f4ef;padding:5pt;font:8pt/1.5 monospace}img{max-width:100%;max-height:125mm}
@media print{dt{break-after:avoid}tr{break-inside:avoid}}"""


def print_html(blocks):
    return ('<!doctype html><html lang="ko"><meta charset="utf-8"><title>ITR 검증 보고서</title><style>' +
            REPORT_STYLE + '</style><body><main>' + html_body(blocks) + '</main></body></html>')


def bilingual_html(korean, english):
    style = """nav{display:flex;gap:.5rem;position:sticky;top:0;background:white;padding:.7rem 0;border-bottom:1px solid #ccd6ce}
button{font:inherit;padding:.4rem .8rem;border:1px solid #174d40;border-radius:.35rem;background:white;color:#174d40;cursor:pointer}
button[aria-pressed=true]{background:#174d40;color:white}button:focus-visible{outline:3px solid #1d73a0;outline-offset:2px}
@media screen{body{max-width:860px;padding:0 clamp(12px,3vw,28px) 28px}}
[hidden]{display:none!important}@media print{nav{display:none}}"""
    controls = '''<nav aria-label="보고서 언어 / Report language">
<button type="button" data-language="ko" lang="ko" aria-pressed="true" aria-controls="report-ko">한국어</button>
<button type="button" data-language="en" lang="en" aria-pressed="false" aria-controls="report-en">English</button>
</nav>'''
    script = '''<script>
const buttons = [...document.querySelectorAll("button[data-language]")];
const titles = {ko: "ITR 검증 보고서", en: "ITR Verification Report"};
function selectLanguage(lang) {
  for (const button of buttons) {
    const selected = button.dataset.language === lang;
    button.setAttribute("aria-pressed", String(selected));
    document.getElementById("report-" + button.dataset.language).hidden = !selected;
  }
  document.documentElement.lang = lang;
  document.title = titles[lang];
}
for (const button of buttons) button.addEventListener("click", () => selectLanguage(button.dataset.language));
</script>'''
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>ITR 검증 보고서</title><style>' + REPORT_STYLE + style + '</style></head><body>' + controls +
            '<main><section id="report-ko" lang="ko">' + html_body(korean) + '</section>'
            '<section id="report-en" lang="en" hidden>' + html_body(english) + '</section></main>' +
            script + '</body></html>')


def english_translations(path, digest):
    if path is None:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"record_sha256", "translations"} or data["record_sha256"] != digest:
        raise ValueError("번역 파일의 record_sha256과 봉인 기록을 확인하세요.")
    translations = data["translations"]
    if not isinstance(translations, dict) or any(not isinstance(value, str) or not value.strip() for value in translations.values()):
        raise ValueError("번역은 원문 문자열에서 비어 있지 않은 영문 문자열로 연결하세요.")
    return translations


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("record", type=Path)
    ap.add_argument("--out", required=True, type=Path, help="새 출력 디렉터리")
    ap.add_argument("--translations", type=Path, help="봉인 기록 해시에 연결된 영문 번역 JSON")
    args = ap.parse_args()
    record = args.record.resolve()
    out = args.out.resolve()
    if out == record.parent or record.parent in out.parents:
        ap.error("원본 attempt 밖의 새 출력 디렉터리를 지정하세요.")
    try:
        raw = record.read_bytes()
        digest = sealed_digest(record.parent, raw)
        r = json.loads(raw)
    except FileNotFoundError:
        ap.error("record.json과 같은 디렉터리에 완료 표식 COMPLETE.json이 필요합니다.")
    except (OSError, ValueError) as error:
        ap.error(f"봉인된 기록을 읽을 수 없습니다. {error}")
    if r["schema_version"] != "1.0":
        ap.error("지원하는 실행 기록 버전은 1.0입니다.")
    try:
        translations = english_translations(args.translations, digest)
    except (OSError, ValueError) as error:
        ap.error(f"영문 번역을 읽을 수 없습니다. {error}")
    media = previews(r, record.parent)
    catalog = load_catalog(r, record.parent)
    korean = list(report_blocks(r, digest, media, catalog))
    english = list(report_blocks(r, digest, media, catalog, language="en", translations=translations))
    payload = {"record": r, "digest": digest, "previews": media}
    embedded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    replay = (HERE / "replay.template.html").read_text(encoding="utf8").replace("/*__ITR_DATA__*/", embedded)
    files = {"replay.html": replay, "report.md": markdown(korean), "report.en.md": markdown(english, "en"),
             "report.html": bilingual_html(korean, english), "print.html": print_html(korean)}
    out.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        with (out / name).open("x", encoding="utf8", newline="\n") as f:
            f.write(content)
    print(f"{out} · {local_time(r['created_at'])} · {digest}")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
