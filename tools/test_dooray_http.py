"""The token is found or the reason is given. No test calls the real keychain or Dooray."""
from __future__ import annotations

import subprocess

import pytest
from dooray_http import resolve_token


def security(rc: int, out: str = ""):
    def run(cmd, **_):
        assert cmd == ["/usr/bin/security", "find-generic-password", "-s", "item", "-w"]
        return subprocess.CompletedProcess(cmd, rc, stdout=out, stderr="")
    return run


def test_the_environment_comes_before_the_keychain() -> None:
    assert resolve_token("item", env={"KB_DOORAY_TOKEN": "a"}, run=security(0, "b\n")) == ("a", "")
    assert resolve_token("item", env={}, run=security(0, "b\n")) == ("b", "")


@pytest.mark.parametrize(("rc", "word"), [(44, "항목 없음"), (36, "잠겨 있을 수 있음"), (0, "비어 있음")])
def test_a_token_that_cannot_be_read_has_a_reason(rc: int, word: str) -> None:
    token, problem = resolve_token("item", env={}, run=security(rc))
    assert token == "" and word in problem and "item" in problem


def test_a_keychain_that_does_not_answer_has_a_reason() -> None:
    def run(*_, **__):
        raise subprocess.TimeoutExpired("security", 10)
    assert "TimeoutExpired" in resolve_token("item", env={}, run=run)[1]
