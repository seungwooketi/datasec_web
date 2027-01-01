"""Are this year's source files complete? If not, `pull_from_sot.py` stops and writes nothing.

At the start of a year a file can be missing or hold only the first projects. It can still be read without an error,
and the website would then be built from half of the data. What counts as complete comes from the files themselves:

- `need_file_of_this_year`: the file carries this year in its name. An older file is not used instead.
- `continuing_projects_listed`: a project in last year's list whose period runs into this year is in this year's list.
- `person_sheets_of_this_year`: the sheets of the people on the roster say this year, not the year they were copied from.
- `everyone_has_a_share`: everybody on the roster has a share in at least one project.

Filling the files takes the first weeks of a year, so that wait is expected. Up to `wait_quietly_until` (month-day) the
monthly job only writes it in its log. After that day it opens a Dooray task, so that the wait cannot go on unseen.

The checks and their exceptions are in `sot_complete.json`. The exceptions are slugs of the website: this repository is
public, so no name and no project number goes in there. The messages do hold names. They go to the screen, the local log
and the Dooray task, never into a pull request.
"""
from __future__ import annotations

import datetime as _dt
import json
import pathlib
import re
import unicodedata
from collections.abc import Callable

import openpyxl
import sot_xlsx as xlsx

CONFIG = pathlib.Path(__file__).with_name("sot_complete.json")
KEYS = {"wait_quietly_until": str, "need_file_of_this_year": list, "continuing_projects_listed": bool, "person_sheets_of_this_year": bool,
        "everyone_has_a_share": bool, "projects_that_stopped_early": list, "people_without_a_share": list}


def load_config(path: pathlib.Path = CONFIG) -> dict:
    """A missing or misspelled key is an error: a check must not go silently off."""
    cfg = json.loads(path.read_text(encoding="utf-8"))
    bad = sorted(set(cfg) ^ set(KEYS)) + sorted(k for k, t in KEYS.items() if k in cfg and not isinstance(cfg[k], t))
    bad += sorted(set(cfg.get("need_file_of_this_year") or ()) - set(xlsx.FILE_STEMS))
    if not bad and not re.fullmatch(r"(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])", cfg["wait_quietly_until"]):
        bad.append("wait_quietly_until")
    if bad:
        raise ValueError(f"{path.name}: {', '.join(bad)}")
    return cfg


def wait_is_expected(cfg: dict, today: _dt.date) -> bool:
    """Is it still the part of the year in which the files are being filled?"""
    return today.strftime("%m-%d") <= cfg["wait_quietly_until"]


def _file(folder: pathlib.Path, key: str, year: int) -> pathlib.Path | None:
    want = f"{year % 100:02d}년 {xlsx.FILE_STEMS[key]}.xlsx"
    return next((p for p in folder.iterdir() if p.is_file() and unicodedata.normalize("NFC", p.name) == want), None)


def _years_of_sheets(path: pathlib.Path, names: set[str]) -> dict[str, set[int]]:
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        out = {}
        for s in wb.sheetnames:
            if s in names:
                text = " ".join(str(v) for row in wb[s].iter_rows(max_row=2, max_col=3, values_only=True)
                                for v in row if v is not None)
                out[s] = {int(y) for y in re.findall(r"(20\d\d)\s*년", text)}
        return out
    finally:
        wb.close()


def missing(folder: pathlib.Path | str, cfg: dict, *, norm: Callable[[str], str], project_slug: dict[str, str],
            member_slug: dict[str, str], today: _dt.date | None = None) -> list[str]:
    """What is missing, one line per check. Empty: the files are complete."""
    folder = pathlib.Path(folder)
    year = (today or _dt.date.today()).year
    yy = f"{year % 100:02d}년"
    if not folder.is_dir():
        return [f"정본 폴더가 없다: {folder}"]
    found = {k: _file(folder, k, year) for k in ("projects", "people")}
    out = [f"{yy} {xlsx.FILE_STEMS[k]}.xlsx 가 없다" for k in cfg["need_file_of_this_year"]
           if _file(folder, k, year) is None]

    if cfg["continuing_projects_listed"] and found["projects"]:
        before = _file(folder, "projects", year - 1)
        if before is None:
            out.append(f"{(year - 1) % 100:02d}년 {xlsx.FILE_STEMS['projects']}.xlsx 가 없어 "
                       f"{yy} 파일에 계속 과제가 다 있는지 확인하지 못한다")
        else:
            now = xlsx.read_projects(found["projects"]).projects
            codes, names = {p.project_no for p in now if p.project_no}, {norm(p.name) for p in now}
            old = xlsx.read_projects(before)
            out += [f"{before.name}: {e}" for e in old.errors]
            gap = {norm(p.name): p.name for p in old.projects
                   if (p.end or "9999") >= f"{year}-01-01" and p.project_no not in codes and norm(p.name) not in names
                   and project_slug.get(norm(p.name)) not in cfg["projects_that_stopped_early"]}
            if gap:
                out.append(f"{yy} {xlsx.FILE_STEMS['projects']}.xlsx 에 {year}년에도 계속되는 과제 {len(gap)}건이 없다: "
                           + ", ".join(gap.values()))

    if found["people"]:
        read = xlsx.read_people(found["people"])
        listed = {p.name for p in read.people}
        label = f"{yy} {xlsx.FILE_STEMS['people']}.xlsx"
        if not listed:
            out.append(f"{label} 의 명단에서 이름을 못 읽었다")
        if cfg["person_sheets_of_this_year"]:
            years = _years_of_sheets(found["people"], listed)
            wrong = sorted(n for n in listed if years.get(n) != {year})
            if wrong:
                out.append(f"{label} 에서 {year}년으로 적힌 개인 시트가 없는 사람 {len(wrong)}명: " + ", ".join(wrong))
        if cfg["everyone_has_a_share"]:
            have = {p.person for p in read.participation}
            empty = sorted(n for n in listed - have if member_slug.get(n) not in cfg["people_without_a_share"])
            if empty:
                out.append(f"{label} 에 참여율이 하나도 없는 사람 {len(empty)}명: " + ", ".join(empty))
    return out
