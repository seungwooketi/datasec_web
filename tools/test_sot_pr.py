"""What the monthly job does with the result of the reader. Nothing leaves the machine: git, GitHub and Dooray are replaced."""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys

import pytest
import sot_complete
import sot_pr


@pytest.fixture
def job(tmp_path, monkeypatch):
    def go(code: int, today: dt.date, **report) -> tuple[int, list[tuple[str, str]], list[str]]:
        sent, ran = [], []
        wt = tmp_path / "wt"
        (wt / "tools").mkdir(parents=True, exist_ok=True)
        shutil.copy(sot_complete.CONFIG, wt / "tools")

        def run(cmd, **_):
            ran.append(" ".join(cmd))
            if "tools/pull_from_sot.py" in cmd:
                (tmp_path / "report.json").write_text(json.dumps(report))
                return subprocess.CompletedProcess(cmd, code, "", "")
            return subprocess.CompletedProcess(cmd, 0, "", "")

        monkeypatch.setattr(sot_pr, "CACHE", tmp_path)
        monkeypatch.setattr(sot_pr, "WT", wt)
        monkeypatch.setattr(sot_pr, "run", run)
        monkeypatch.setattr(sot_pr, "kst_today", lambda: today)
        monkeypatch.setattr(sot_pr, "dooray", lambda subject, body, dry: sent.append((subject, body)) or "sent")
        monkeypatch.setattr(sys, "argv", ["sot_pr.py", "--dry-run"])
        return sot_pr.main(), sent, ran
    return go


def test_an_expected_wait_opens_no_task_and_builds_nothing(job) -> None:
    code, sent, ran = job(sot_pr.WAITING, dt.date(2027, 2, 1), waiting=["a file is missing"])
    assert (code, sent) == (0, [])
    assert not any("build.py" in c or "push" in c for c in ran)


def test_a_wait_that_goes_on_too_long_is_reported_with_what_is_missing(job) -> None:
    code, sent, _ = job(sot_pr.WAITING, dt.date(2027, 3, 1), waiting=["a file is missing"])
    assert code == 1 and len(sent) == 1 and "a file is missing" in sent[0][1]


def test_a_real_failure_is_reported_early_in_the_year_too(job) -> None:
    code, sent, _ = job(1, dt.date(2027, 2, 1), errors=["no heading found"], waiting=["a file is missing"])
    assert code == 1 and len(sent) == 1 and "no heading found" in sent[0][1]
