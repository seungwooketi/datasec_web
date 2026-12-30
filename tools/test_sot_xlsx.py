"""The reader of the yearly Excel files. Every name, number and title here is made up."""
from __future__ import annotations

import dataclasses
import datetime as dt
import pathlib
import unicodedata

import openpyxl
import sot_xlsx as xlsx

HEAD = ["과제번호", "과제명", "과제성격", "사업명", "과제 기간", None, "계정", "책임자 사번", "책임자 이름", "연구 기간", None, "총사업비"]
MONTHS = [f"{m}월" for m in range(1, 13)]
SHARES = ["과제명", "계정번호", "책임유형", "과제기간", "참여연구원", "역할", *MONTHS]
HIDDEN = "HIDDEN"
"""Stands in every cell that must not be read."""


def book(path: pathlib.Path, sheets: dict[str, list[list]]) -> pathlib.Path:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        for row in rows:
            ws.append(row)
    wb.save(path)
    return path


def row(no="441X0001", name="(C)가상 과제", agency="과기정통부", start="2024.06.01", end="2026.12.31", acct="441X0002", pi="김가상"):
    return [no, name, agency, "사업", start, end, acct, HIDDEN, pi, "2026.01.01", "2026.06.30", HIDDEN]


def projects(tmp_path, *rows, head=HEAD, sheet="Sheet1", name="p.xlsx") -> pathlib.Path:
    return book(tmp_path / name, {sheet: [head, *rows]})


def people(tmp_path, rows, name="s.xlsx", **sheets) -> pathlib.Path:
    return book(tmp_path / name, {
        "명단": [["연구원 명단"], ["※ 이름은 각 연구원 시트명과 반드시 일치해야 합니다"], ["번호", "이름(시트명)", "비고"],
               [1, "김가상", "책임"], [2, "이가상", "선임"]],
        "김가상": [[], [], SHARES, *rows], "이가상": [[], [], SHARES], **sheets})


def test_a_number_says_its_source_and_kind_and_an_unknown_letter_stays_open() -> None:
    assert xlsx.decode("441X0001") == ("과기부", "주관")
    assert xlsx.decode("424X0001") == ("산업부", "참여(공동)")
    assert xlsx.decode("4Z70001X") == (None, None)
    for bad in ("", "441X000", "541X0001", "441X00011", "441x0001"):
        assert xlsx.decode(bad) == (None, None)


def test_a_project_is_read_by_exact_headings_and_nothing_else_of_its_row(tmp_path) -> None:
    """The column of the employee number stands before the name and starts with the same word."""
    r = xlsx.read_projects(projects(tmp_path, row()))
    assert not r.errors and not r.warnings
    [p] = r.projects
    assert p == xlsx.SotProject(name="(C)가상 과제", standing="수행", project_no="441X0001", account_no="441X0002",
                                start="2024-06-01", end="2026-12-31", pi="김가상", role="주관")
    assert HIDDEN not in dataclasses.astuple(p)


def test_the_export_by_account_is_read_too_without_the_employee_number(tmp_path) -> None:
    head = ["과제", "과제기간", None, None, "계정기간", None, None, "책임자", None, "실행예산"]
    day = dt.datetime
    good = ["(C)가상 과제", "444X0001", day(2024, 6, 1), day(2026, 12, 31), "444X0002", day(2026, 1, 1), day(2026, 6, 30), "김가상", HIDDEN, HIDDEN]
    r = xlsx.read_projects(projects(tmp_path, good, ["합계"], head=head))
    assert not r.errors and not r.warnings
    assert r.projects == [xlsx.SotProject("(C)가상 과제", "수행", "444X0001", "444X0002", "2024-06-01", "2026-12-31", "김가상", "참여(공동)")]
    bad = ["다른 과제", "441X0001", None, None, "444X0002", None, None, "0000", HIDDEN, HIDDEN]
    r = xlsx.read_projects(projects(tmp_path, bad, head=head))
    assert r.projects[0].pi is None and len(r.warnings) == 3
    head[8] = "사번"
    assert xlsx.read_projects(projects(tmp_path, good, head=head)).errors


def test_what_does_not_fit_is_reported(tmp_path) -> None:
    def warned(**changed) -> str:
        return " ".join(xlsx.read_projects(projects(tmp_path, row(**changed))).warnings)

    assert "성격 어긋남" in warned(acct="444X0002")
    assert "재원 어긋남" in warned(agency="산업부")
    assert "모양이 아니다" in warned(acct="없음")
    assert "과제 기간을 못 읽었다" in warned(end=None)
    r = xlsx.read_projects(projects(tmp_path, row(pi="0000")))
    assert r.projects[0].pi is None and "숫자" in r.warnings[0]


def test_a_file_that_cannot_be_read_is_an_error(tmp_path) -> None:
    changed = ["책임자" if h == "책임자 이름" else h for h in HEAD]
    full = ["종료" if i == 5 else h for i, h in enumerate(HEAD)]
    for path in (projects(tmp_path, row(), sheet="다른 시트"), projects(tmp_path, row(), head=changed), projects(tmp_path),
                 projects(tmp_path, row(), head=full)):
        r = xlsx.read_projects(path)
        assert r.errors and not r.projects


def test_total_and_example_rows_are_left_out(tmp_path) -> None:
    r = xlsx.read_projects(projects(tmp_path, row(name="예시"), row(), [None, "합계"]))
    assert [p.name for p in r.projects] == ["(C)가상 과제"]


def test_only_a_listed_person_with_a_share_takes_part(tmp_path) -> None:
    rows = [["(C)가상 과제", "441X0002", "주관", "2024.06.01~2026.12", None, None],
            [None, None, None, None, "김가상", "책임자", 0.2, 0.1],
            [None, None, None, None, "이가상", "참여연구원"],
            [None, None, None, None, "박바깥", "참여연구원", 0.5]]
    r = xlsx.read_people(people(tmp_path, rows, 외부과제=[SHARES, ["바깥 과제", None], [None, None, None, None, "이가상", None, 0.3]]))
    assert [p.name for p in r.people] == ["김가상", "이가상"] and not r.warnings
    assert r.participation == [
        xlsx.SotParticipation("김가상", "(C)가상 과제", "441X0002", "책임자", False, (0.2, 0.1) + (0.0,) * 10),
        xlsx.SotParticipation("이가상", "바깥 과제", None, "참여연구원", True, (0.3,) + (0.0,) * 11)]


def test_a_list_of_people_that_does_not_fit_the_sheets_is_reported(tmp_path) -> None:
    r = xlsx.read_people(book(tmp_path / "a.xlsx", {"명단": [["번호", "이름"], [1, "김가상"]], "박바깥": [SHARES]}))
    assert any("명단에는 있으나" in w for w in r.warnings) and any("개인 시트는 있으나" in w for w in r.warnings)
    r = xlsx.read_people(book(tmp_path / "b.xlsx", {"명단": [["아무 말"]]}))
    assert not r.people and r.warnings


def test_the_staff_list_gives_name_rank_and_kind_only(tmp_path) -> None:
    head = ["연번", "성명", "사번", "직책", "직위", "구분", "입사일"]
    staff, errors = xlsx.read_staff(book(tmp_path / "a.xlsx", {"직원명부": [
        ["직원명부"], head, [1, "김가상", HIDDEN, HIDDEN, "수석", "연구직", HIDDEN], ["예시", "예시"]]}))
    assert staff == [xlsx.SotStaff("김가상", "수석", "연구직")] and not errors
    for sheets in ({"명단": [["x"]]}, {"직원명부": [["x"]]}, {"직원명부": [head]}):
        assert xlsx.read_staff(book(tmp_path / "b.xlsx", sheets))[1]


def test_the_newest_year_is_read_and_a_working_copy_is_not() -> None:
    names = ["26년 부서 현황.xlsx", "27년 부서 현황.xlsx", "27년 부서 현황_초안.xlsx", "28년 부서 현황-2801.xlsx", "2028년 부서 현황.xlsx"]
    assert xlsx.pick_latest("proposals", names) == ("27년 부서 현황.xlsx", 2027)
    assert xlsx.pick_latest("projects", names) == (None, None)
    assert xlsx.pick_latest("proposals", [unicodedata.normalize("NFD", names[0])])[1] == 2026


def test_a_missing_file_is_an_error_and_an_old_one_a_warning(tmp_path) -> None:
    projects(tmp_path, row(), name="26년 수행과제 현황.xlsx")
    got = xlsx.read_all(tmp_path, today=dt.date(2027, 1, 5))
    assert len(got["projects"].projects) == 1 and "27년 수행과제 현황.xlsx 가 아직 없다" in got["projects"].warnings[0]
    assert got["proposals"].errors and got["people"].errors
