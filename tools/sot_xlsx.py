"""Read the yearly Excel files that the website's data comes from. Reading only.

Three files, always the newest year: `{YY}년 수행과제 현황.xlsx` (projects), `{YY}년 부서 현황.xlsx` (staff)
and `{YY}년 부서 참여율.xlsx` (who works on which project). `pull_from_sot.py` merges the result into `data/`.

Rules:
- Columns are found by their heading, never by number. A file that cannot be read is an error, not zero rows.
- Only the listed columns are read. Employee numbers, amounts and dates of joining are never taken from a row.
- The monthly shares are not public. They only decide the order of a person's projects.
- This repository is public: no real row, name, project number or count goes into this file or its tests.

It began as a copy of the reader in KETI-KB, cut down to what the website needs.
"""
from __future__ import annotations

import datetime as _dt
import pathlib
import re
import unicodedata
from dataclasses import dataclass, field

import openpyxl

KETI_CODE = re.compile(r"^4[0-9A-Z]{7}$")
"""A project or account number. Its second character is the source of the money, its third the kind of participation."""

SOURCE = {
    "0": "자체", "1": "수탁(민간)", "2": "산업부", "3": "방통위", "4": "과기부",
    "5": "중기부", "6": "국토부", "8": "지자체", "9": "수익금", "A": "농림부",
    "B": "교육부", "C": "문화부", "D": "국방/방위청", "F": "해수부",
    "G": "고용노동부", "H": "환경부", "M": "기재부", "P": "행안부",
    "R": "특허청", "W": "보건복지부",
}
NATURE = {
    "1": "주관", "4": "참여(공동)", "6": "위탁", "9": "기타",
    "C": "기업수탁", "D": "기업 외 수탁", "P": "기업용역", "Q": "기업 외 용역",
}

EXAMPLE = "예시"
"""The sheets hold example rows that look like real ones; this word marks them."""


def decode(code: str) -> tuple[str | None, str | None]:
    if not code or not KETI_CODE.match(code):
        return None, None
    return SOURCE.get(code[1]), NATURE.get(code[2])


@dataclass(frozen=True, slots=True)
class SotProject:
    name: str
    standing: str
    project_no: str | None = None
    account_no: str | None = None
    start: str | None = None
    end: str | None = None
    pi: str | None = None
    role: str | None = None


@dataclass(frozen=True, slots=True)
class SotPerson:
    name: str


@dataclass(frozen=True, slots=True)
class SotParticipation:
    person: str
    project_name: str
    account_no: str | None
    role: str
    external: bool = False
    """A project another department leads."""
    months: tuple[float, ...] = ()
    """Shares of January to December. Not public: used for the order only."""


@dataclass(frozen=True, slots=True)
class SotStaff:
    name: str
    rank: str | None = None
    kind: str | None = None


@dataclass
class SotRead:
    projects: list[SotProject] = field(default_factory=list)
    people: list[SotPerson] = field(default_factory=list)
    participation: list[SotParticipation] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    """The file could not be read. The caller must stop and write nothing."""
    name: str = ""


HEAD_MAX = 20


def _is_head_cell(v) -> bool:
    if not isinstance(v, str):
        return False
    s = v.strip()
    return bool(s) and len(s) <= HEAD_MAX and "※" not in s and not s.startswith("■")


def _headers(ws, must: tuple[str, ...], limit: int = 12) -> tuple[int, dict[str, int]]:
    """The first row that holds all the words of `must`. One word is not enough: a line of guidance above can hold it."""
    want = tuple(re.sub(r"\s+", "", m) for m in must)
    for i, row in enumerate(ws.iter_rows(max_row=limit, max_col=40, values_only=True)):
        cells: dict[str, int] = {}
        for j, v in enumerate(row):
            if _is_head_cell(v):
                cells.setdefault(re.sub(r"\s+", "", v), j)
        if cells and all(any(m == k or m in k for k in cells) for m in want):
            return i, dict(cells)
    return -1, {}


def _col(hdr: dict[str, int], *names: str) -> int | None:
    for n in names:
        n2 = re.sub(r"\s+", "", n)
        if n2 in hdr:
            return hdr[n2]
        for k, j in hdr.items():
            if k.startswith(n2):
                return j
    return None


def _txt(v) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _date(v) -> str | None:
    if isinstance(v, (_dt.datetime, _dt.date)):
        return v.strftime("%Y-%m-%d")
    s = _txt(v)
    if not s:
        return None
    m = re.match(r"(\d{4})[.\-/](\d{1,2})(?:[.\-/](\d{1,2}))?", s)
    if m:
        y, mo, d = m.group(1), int(m.group(2)), int(m.group(3) or 1)
        return f"{y}-{mo:02d}-{d:02d}"
    return None


def _is_example(v) -> bool:
    return _txt(v) == EXAMPLE


PROJECT_SHEET = "Sheet1"

PROJECT_HEADS = {
    "과제번호": "project_no",
    "과제명": "name",
    "과제성격": "agency",
    "과제 기간": "period",
    "계정": "account_no",
    "책임자 이름": "pi",
}


# Exact headings only. A search by the first letters would take the column of the employee number for the name,
# and that value would be published. The heading of the period covers two cells: the end date is in the right one.
AGENCY_SAME = {"과기정통부": "과기부", "문체부": "문화부"}


ACCOUNT_HEADS = {"과제": "name", "과제기간": "project_no", "계정기간": "account_no", "책임자": "pi"}
"""The other export of the same list, one row per account. A heading covers several cells: `과제기간` and `계정기간` the
number, the start and the end, `책임자` the name and the employee number. The last one is never read."""


def read_projects(path: pathlib.Path | str) -> SotRead:
    out = SotRead(name=pathlib.Path(path).name)
    wb = openpyxl.load_workbook(pathlib.Path(path), data_only=True, read_only=True)
    try:
        if PROJECT_SHEET not in wb.sheetnames:
            out.errors.append(f"시트가 없다: {PROJECT_SHEET} (있는 시트: {', '.join(wb.sheetnames)})")
            return out
        _read_project_sheet(wb[PROJECT_SHEET], out)
    finally:
        wb.close()
    if not out.projects and not out.errors:
        out.errors.append(f"{PROJECT_SHEET}: 수행 과제를 하나도 못 읽었다")
    return out


def _exact_heads(row, heads: dict[str, str]) -> dict[str, int]:
    want = {re.sub(r"\s+", " ", h).strip(): key for h, key in heads.items()}
    got: dict[str, int] = {}
    for j, v in enumerate(row):
        if isinstance(v, str):
            h = re.sub(r"\s+", " ", v).strip()
            if h in want and want[h] not in got:
                got[want[h]] = j
    return got


def _read_project_sheet(ws, out: SotRead) -> None:
    first = next(ws.iter_rows(max_row=1, max_col=60, values_only=True), ())
    if len(cols := _exact_heads(first, ACCOUNT_HEADS)) == len(ACCOUNT_HEADS):
        _read_account_rows(ws, first, cols, out)
        return
    rows = ws.iter_rows(max_col=60, values_only=True)
    hrow, cols = -1, {}
    head = None
    for i, row in enumerate(rows):
        if i >= 5:
            break
        cols = _exact_heads(row, PROJECT_HEADS)
        if len(cols) == len(PROJECT_HEADS):
            hrow, head = i, row
            break
    if hrow < 0:
        out.errors.append(f"{PROJECT_SHEET}: 머리글을 못 찾았다 — 필요한 열 "
                          f"{', '.join(PROJECT_HEADS)} 가 한 행에 다 있어야 한다")
        return
    c_end = cols["period"] + 1
    if c_end >= len(head) or head[c_end] not in (None, ""):
        out.errors.append(f"{PROJECT_SHEET}: `과제 기간` 오른쪽 칸(종료일)이 머리글 없는 칸이 아니다")
        return

    def cell(row, j):
        return row[j] if j is not None and j < len(row) else None

    for n, row in enumerate(ws.iter_rows(min_row=hrow + 2, max_col=60, values_only=True),
                            start=hrow + 2):
        name = _txt(cell(row, cols["name"]))
        if not name or name.startswith("합계") or _is_example(name):
            continue
        proj_no = _txt(cell(row, cols["project_no"]))
        acct_no = _txt(cell(row, cols["account_no"]))
        for label, code in (("과제번호", proj_no), ("계정", acct_no)):
            if code and not KETI_CODE.match(code):
                out.warnings.append(f"{PROJECT_SHEET}:{n} {label} 모양이 아니다 — 비운다")
        proj_no = proj_no if proj_no and KETI_CODE.match(proj_no) else None
        acct_no = acct_no if acct_no and KETI_CODE.match(acct_no) else None
        start, end = _date(cell(row, cols["period"])), _date(cell(row, c_end))
        if not (start and end):
            out.warnings.append(f"{PROJECT_SHEET}:{n} 과제 기간을 못 읽었다 — {name[:30]}")
        n_proj, n_acct = decode(proj_no or "")[1], decode(acct_no or "")[1]
        # Two numbers that disagree are reported, not settled here.
        if n_proj and n_acct and n_proj != n_acct:
            out.warnings.append(f"{PROJECT_SHEET}:{n} 성격 어긋남 — 과제번호 {n_proj} · 계정 {n_acct}")
        label = _txt(cell(row, cols["agency"]))
        src = decode(proj_no or acct_no or "")[0]
        if label and src and AGENCY_SAME.get(label, label) != src:
            out.warnings.append(f"{PROJECT_SHEET}:{n} 재원 어긋남 — 코드 {src} · 표기 {label}")
        pi = _txt(cell(row, cols["pi"]))
        if pi and re.search(r"\d", pi):
            out.warnings.append(f"{PROJECT_SHEET}:{n} 책임자 이름에 숫자가 있다 — 비운다")
            pi = None
        out.projects.append(SotProject(
            name=name, standing="수행", project_no=proj_no, account_no=acct_no,
            start=start, end=end, pi=pi, role=n_proj or n_acct))


def _read_account_rows(ws, head, cols: dict[str, int], out: SotRead) -> None:
    c_no = cols["project_no"]
    empty = (c_no + 1, c_no + 2, cols["account_no"] + 1, cols["account_no"] + 2, cols["pi"] + 1)
    if any(j < len(head) and head[j] not in (None, "") for j in empty):
        out.errors.append(f"{PROJECT_SHEET}: 머리글 오른쪽의 이어진 칸이 비어 있지 않다")
        return
    for n, row in enumerate(ws.iter_rows(min_row=2, max_col=60, values_only=True), start=2):
        name = _txt(row[cols["name"]])
        if not name or name.startswith("합계") or _is_example(name):
            continue
        codes = []
        for label, key in (("과제번호", "project_no"), ("계정", "account_no")):
            code = _txt(row[cols[key]])
            if code and not KETI_CODE.match(code):
                out.warnings.append(f"{PROJECT_SHEET}:{n} {label} 모양이 아니다 — 비운다")
                code = None
            codes.append(code)
        start, end = _date(row[c_no + 1]), _date(row[c_no + 2])
        if not (start and end):
            out.warnings.append(f"{PROJECT_SHEET}:{n} 과제 기간을 못 읽었다 — {name[:30]}")
        n_proj, n_acct = decode(codes[0] or "")[1], decode(codes[1] or "")[1]
        if n_proj and n_acct and n_proj != n_acct:
            out.warnings.append(f"{PROJECT_SHEET}:{n} 성격 어긋남 — 과제번호 {n_proj} · 계정 {n_acct}")
        pi = _txt(row[cols["pi"]])
        if pi and re.search(r"\d", pi):
            out.warnings.append(f"{PROJECT_SHEET}:{n} 책임자 이름에 숫자가 있다 — 비운다")
            pi = None
        out.projects.append(SotProject(name=name, standing="수행", project_no=codes[0], account_no=codes[1],
                                       start=start, end=end, pi=pi, role=n_proj or n_acct))


ROSTER_SHEET = "명단"
VIEW_SHEET = "관리뷰"
EXTERNAL_SHEET = "외부과제"
NOT_PEOPLE = {VIEW_SHEET, ROSTER_SHEET, EXTERNAL_SHEET}


def read_people(path: pathlib.Path | str) -> SotRead:
    out = SotRead()
    wb = openpyxl.load_workbook(pathlib.Path(path), data_only=True, read_only=True)
    try:
        by_sheet = [s for s in wb.sheetnames if s not in NOT_PEOPLE]
        if ROSTER_SHEET in wb.sheetnames:
            _read_roster(wb[ROSTER_SHEET], out)
        if not out.people:
            out.warnings.append(f"`{ROSTER_SHEET}` 에서 이름을 못 읽었다 — 시트 이름만으로 확정하지 않는다")
            return out

        listed = {p.name for p in out.people}
        for n in sorted(listed - set(by_sheet)):
            out.warnings.append(f"명단에는 있으나 개인 시트가 없다: {n}")
        for n in sorted(set(by_sheet) - listed):
            out.warnings.append(f"개인 시트는 있으나 명단에 없다: {n}")

        for sheet in by_sheet:
            if sheet in listed:
                _read_participation(wb[sheet], sheet, False, listed, out)
        if EXTERNAL_SHEET in wb.sheetnames:
            _read_participation(wb[EXTERNAL_SHEET], EXTERNAL_SHEET, True, listed, out)
    finally:
        wb.close()
    return out


def _read_roster(ws, out: SotRead) -> None:
    hrow, hdr = _headers(ws, ("이름",), limit=20)
    if hrow < 0:
        return
    c_name = _col(hdr, "이름(시트명)", "이름")
    if c_name is None:
        return
    for row in ws.iter_rows(min_row=hrow + 2, max_col=8, values_only=True):
        name = _txt(row[c_name]) if c_name < len(row) else None
        if not name or len(name) > 6 or any(ch.isdigit() for ch in name) \
                or "]" in name or "※" in name:
            continue
        out.people.append(SotPerson(name=name))


def _read_participation(ws, sheet: str, external: bool, listed: set[str], out: SotRead) -> None:
    hrow, hdr = _headers(ws, ("과제명", "참여연구원", "역할"))
    if hrow < 0:
        out.warnings.append(f"{sheet}: 참여 머리행을 못 찾았다 — 읽지 않는다")
        return
    c_name, c_acct = _col(hdr, "과제명"), _col(hdr, "계정번호")
    c_who, c_role = _col(hdr, "참여연구원"), _col(hdr, "역할")
    if None in (c_name, c_who, c_role):
        return
    m0, m1 = c_role + 1, c_role + 13

    cur_name = cur_acct = None
    for row in ws.iter_rows(min_row=hrow + 2, max_col=40, values_only=True):
        if not row:
            continue
        head = _txt(row[c_name]) if c_name < len(row) else None
        if head:
            cur_name = head
            acct = _txt(row[c_acct]) if c_acct is not None and c_acct < len(row) else None
            cur_acct = acct if acct and KETI_CODE.match(acct) else None
            continue
        who = _txt(row[c_who]) if c_who < len(row) else None
        if not cur_name or not who or who not in listed:
            continue
        months = tuple(float(v) if isinstance(v, (int, float)) else 0.0
                       for v in (list(row[m0:m1]) + [None] * 12)[:12])
        # Every sheet lists the whole department: only a person with a share takes part.
        if sum(months) <= 0:
            continue
        out.participation.append(SotParticipation(
            person=who, project_name=cur_name, account_no=cur_acct,
            role=_txt(row[c_role]) or "참여연구원", external=external, months=months))


STAFF_SHEET = "직원명부"
STAFF_HEADS = {"성명": "name", "직위": "rank", "구분": "kind"}


def read_staff(path: pathlib.Path | str) -> tuple[list[SotStaff], list[str]]:
    wb = openpyxl.load_workbook(pathlib.Path(path), data_only=True, read_only=True)
    try:
        if STAFF_SHEET not in wb.sheetnames:
            return [], [f"시트가 없다: {STAFF_SHEET}"]
        ws = wb[STAFF_SHEET]
        hrow, cols = -1, {}
        for i, row in enumerate(ws.iter_rows(max_row=8, max_col=30, values_only=True)):
            cols = _exact_heads(row, STAFF_HEADS)
            if len(cols) == len(STAFF_HEADS):
                hrow = i
                break
        if hrow < 0:
            return [], [f"{STAFF_SHEET}: 머리글({', '.join(STAFF_HEADS)})을 못 찾았다"]
        out: list[SotStaff] = []
        for row in ws.iter_rows(min_row=hrow + 2, max_col=30, values_only=True):
            def get(k):
                j = cols[k]
                return _txt(row[j]) if j < len(row) else None
            name = get("name")
            if not name or _is_example(name):
                continue
            out.append(SotStaff(name=name, rank=get("rank"), kind=get("kind")))
        return out, ([] if out else [f"{STAFF_SHEET}: 사람을 하나도 못 읽었다"])
    finally:
        wb.close()


FILE_STEMS = {
    "projects": "수행과제 현황",
    "proposals": "부서 현황",
    "people": "부서 참여율",
}


# `{YY}년 {stem}.xlsx` exactly: a working copy with another ending is not the source.
def _file_re(key: str) -> re.Pattern:
    return re.compile(rf"^(\d{{2}})년 {re.escape(FILE_STEMS[key])}\.xlsx$")


def pick_latest(key: str, names) -> tuple[str | None, int | None]:
    rx = _file_re(key)
    best: tuple[int, str] | None = None
    for raw in names:
        nm = unicodedata.normalize("NFC", raw.rsplit("/", 1)[-1])
        m = rx.match(nm)
        if m and (best is None or int(m.group(1)) > best[0]):
            best = (int(m.group(1)), raw)
    return (best[1], 2000 + best[0]) if best else (None, None)


def resolve_files(folder: pathlib.Path | str,
                  today: _dt.date | None = None) -> tuple[dict[str, str | None], list[str]]:
    folder = pathlib.Path(folder)
    today = today or _dt.date.today()
    names = [p.name for p in folder.iterdir() if p.is_file()] if folder.is_dir() else []
    files: dict[str, str | None] = {}
    warnings: list[str] = []
    for key in FILE_STEMS:
        name, year = pick_latest(key, names)
        files[key] = name
        if name and year < today.year:
            warnings.append(f"{today.year % 100:02d}년 {FILE_STEMS[key]}.xlsx 가 아직 없다 — "
                            f"{unicodedata.normalize('NFC', name)} 를 읽는다")
    return files, warnings


# The staff file is only looked up here: `read_staff` reads its one sheet the website needs.
def read_all(folder: pathlib.Path | str, today: _dt.date | None = None) -> dict[str, SotRead]:
    folder = pathlib.Path(folder)
    files, notes = resolve_files(folder, today)
    out: dict[str, SotRead] = {}
    for key in FILE_STEMS:
        fn = files[key]
        if fn is None:
            r = SotRead(name=f"{{YY}}년 {FILE_STEMS[key]}.xlsx")
            r.errors.append(f"정본 파일이 없다: {{YY}}년 {FILE_STEMS[key]}.xlsx")
            out[key] = r
            continue
        r = {"projects": read_projects, "proposals": lambda _: SotRead(), "people": read_people}[key](folder / fn)
        r.name = unicodedata.normalize("NFC", fn)
        r.warnings[:0] = [w for w in notes if FILE_STEMS[key] in w]
        out[key] = r
    return out
