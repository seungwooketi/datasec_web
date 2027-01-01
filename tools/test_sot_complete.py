"""The check that this year's source files are complete. Every name, number and title here is made up."""
from __future__ import annotations

import datetime as dt
import json
import re

import pytest
import sot_complete as sc
from test_sot_xlsx import MONTHS, SHARES, book, projects, row

TODAY = dt.date(2027, 1, 5)
SLUGS = {"가상 과제": "made-up", "나상 과제": "second"}


def norm(name: str) -> str:
    return re.sub(r"^\([A-Z]\)", "", name).strip()


def shares(tmp_path, year=2027, who=("김가상", "이가상"), name="27년 부서 참여율.xlsx"):
    def sheet(n):
        rows = [[f"{n} 과제 참여율"], [f"{year}년 (단위: %)"], SHARES, ["(C)가상 과제", "441X0002"]]
        return rows + ([[None, None, None, None, n, "책임자", *[0.1] * len(MONTHS)]] if n in who else [])
    return book(tmp_path / name, {"명단": [["번호", "이름(시트명)"], [1, "김가상"], [2, "이가상"]],
                                  "김가상": sheet("김가상"), "이가상": sheet("이가상")})


def full(tmp_path) -> None:
    projects(tmp_path, row(end="2027.12.31"), row(no="441X0003", name="나상 과제", end="2026.12.31"),
             name="26년 수행과제 현황.xlsx")
    projects(tmp_path, row(end="2027.12.31", acct="441X0009"), name="27년 수행과제 현황.xlsx")
    shares(tmp_path)


def check(tmp_path, **change) -> list[str]:
    return sc.missing(tmp_path, sc.load_config() | change, norm=norm, project_slug=SLUGS,
                      member_slug={"김가상": "kim", "이가상": "lee"}, today=TODAY)


def test_complete_files_pass_and_a_project_that_ended_last_year_is_not_missed(tmp_path) -> None:
    full(tmp_path)
    assert check(tmp_path) == []


@pytest.mark.parametrize("name", ["27년 수행과제 현황.xlsx", "27년 부서 참여율.xlsx"])
def test_a_missing_file_is_named_and_an_older_or_a_working_copy_does_not_stand_in(tmp_path, name) -> None:
    full(tmp_path)
    (tmp_path / name).rename(tmp_path / name.replace(".xlsx", "_작성중.xlsx"))
    shares(tmp_path, 2026, name="26년 부서 참여율.xlsx")
    assert check(tmp_path) == [f"{name} 가 없다"]


def test_a_continuing_project_that_is_not_listed_yet_is_named_unless_it_stopped_early(tmp_path) -> None:
    full(tmp_path)
    projects(tmp_path, row(no="441X0007", name="새 과제"), name="27년 수행과제 현황.xlsx")
    [line] = check(tmp_path)
    assert "1건" in line and "가상 과제" in line and "나상" not in line
    assert check(tmp_path, projects_that_stopped_early=["made-up"]) == []


def test_without_last_years_list_it_cannot_tell_and_says_so(tmp_path) -> None:
    full(tmp_path)
    (tmp_path / "26년 수행과제 현황.xlsx").unlink()
    [line] = check(tmp_path)
    assert "확인하지 못한다" in line


def test_a_person_without_a_share_is_named_unless_excepted(tmp_path) -> None:
    full(tmp_path)
    shares(tmp_path, who=("김가상",))
    [line] = check(tmp_path)
    assert "1명: 이가상" in line
    assert check(tmp_path, people_without_a_share=["lee"]) == []


def test_sheets_copied_from_last_year_are_not_this_years(tmp_path) -> None:
    full(tmp_path)
    shares(tmp_path, year=2026)
    [line] = check(tmp_path)
    assert "2명" in line


def test_a_misspelled_or_missing_key_stops_the_tool(tmp_path) -> None:
    cfg = sc.load_config()
    cfg["everyone_has_share"] = cfg.pop("everyone_has_a_share")
    p = tmp_path / "c.json"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(ValueError, match="everyone_has"):
        sc.load_config(p)


@pytest.mark.parametrize(("day", "quiet"), [((1, 2), True), ((2, 28), True), ((3, 1), False), ((12, 1), False)])
def test_the_wait_is_expected_only_early_in_the_year(day, quiet) -> None:
    assert sc.wait_is_expected(sc.load_config(), dt.date(2027, *day)) is quiet


def test_a_wrong_last_day_of_the_wait_is_an_error(tmp_path) -> None:
    f = tmp_path / "c.json"
    f.write_text(json.dumps(json.loads(sc.CONFIG.read_text()) | {"wait_quietly_until": "2-30"}))
    with pytest.raises(ValueError, match="wait_quietly_until"):
        sc.load_config(f)
