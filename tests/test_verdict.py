"""Five reference cases."""

import pytest

from candler.verdict import decide

NO_FLAGS = {"overbroad_permission": False, "unpinned_global_install": False, "env_conflict": False,
            "auto_hooks": False, "default_telemetry": False, "unverifiable_binary": False}


def code(existence="confirmed", findings=(), **flags):
    return {"kind": "code", "existence": existence, "findings": list(findings), "flags": {**NO_FLAGS, **flags}}


@pytest.mark.parametrize("target,expected", [
    # design skill: partly confirmed source, unpinned global install, conflicts with setup
    (code("partial", unpinned_global_install=True, env_conflict=True), "fix"),
    # security audit skill from a company org, clean
    (code("confirmed"), "install"),
    # design plugin: auto hooks, downloaded binary, overlaps with other skills
    (code("confirmed", auto_hooks=True, unverifiable_binary=True, env_conflict=True), "fix"),
    # memory plugin: telemetry on by default, many hooks
    (code("confirmed", auto_hooks=True, default_telemetry=True, env_conflict=True), "fix"),
    # Korean values still work
    ({"kind": "code", "existence": "부분 확인", "findings": [], "flags": NO_FLAGS}, "fix"),
])
def test_recorded_cases(target, expected):
    assert decide(target)[0] == expected


def test_real_critical_discards_even_if_confirmed():
    assert decide(code(findings=[{"severity": "CRITICAL", "real": True}]))[0] == "discard"


def test_false_positive_critical_does_not_discard():
    assert decide(code(findings=[{"severity": "CRITICAL", "real": False}]))[0] == "install"


@pytest.mark.parametrize("ex", ["no-source", "impersonation", "출처 없음"])
def test_code_without_source_is_discarded(ex):
    assert decide(code(ex))[0] == "discard"


def test_prompt_paths():
    assert decide({"kind": "prompt", "existence": "confirmed", "prompt_reproduced": True})[0] == "use"
    assert decide({"kind": "prompt", "existence": "confirmed", "prompt_reproduced": False})[0] == "discard"
    assert decide({"kind": "prompt", "existence": "confirmed", "prompt_reproduced": None})[0] == "hold"


def test_app_and_info_and_errors():
    assert decide({"kind": "app", "existence": "confirmed"})[0] == "out-of-scope"
    assert decide({"kind": "info", "existence": "partial"})[0] == "partly-inaccurate"
    assert decide({"kind": "code", "existence": "maybe"})[0] == "input-error"
    assert decide({"kind": "widget", "existence": "confirmed"})[0] == "input-error"
