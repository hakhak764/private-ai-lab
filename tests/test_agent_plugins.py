"""Coding-agent plugins (integrations/): dev profile, session vault, Claude Code hooks, OpenCode bridge.
All values are invented."""
import json
import os
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from integrations import agent_core as core

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "integrations" / "claude-code" / "hook.py"
CLI = ROOT / "integrations" / "agent_cli.py"


@pytest.fixture(autouse=True)
def state(tmp_path, monkeypatch):
    monkeypatch.setenv("DATAMUZZLE_STATE_DIR", str(tmp_path / "state"))
    for k in ("DATAMUZZLE_PROFILE", "DATAMUZZLE_PROMPT", "DATAMUZZLE_RESTORE_SHELL", "DATAMUZZLE_DISABLE"):
        monkeypatch.delenv(k, raising=False)
    return tmp_path / "state"


def hook(event: dict, **env) -> dict | None:
    r = subprocess.run([sys.executable, "-I", str(HOOK)], input=json.dumps(event), capture_output=True, text=True,
                       env={**os.environ, **env}, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else None


def values(text: str) -> list[str]:
    return [e.value for e in core.find(text, "dev")]


# ------------------------------------------------------------ dev profile

@pytest.mark.parametrize("code", [
    "ts = 1734567890\nsize = 12345678",
    "for d in range(20240101, 20241231): pass",
    "os.chmod(p, 0o170000)",
    "commit 4f2a9c1e0b7d6a5c3e2f1a0b9c8d7e6f5a4b3c2d1e0f",
    '"integrity": "sha512-Kq5sNclPz7QV2+lfQIqk2uMhZQXNRe5Ba7Sb3x0kqTL0p5n1kFQ3Q=="',
    "token = self.next_token()\npassword: None",
    "git remote add origin git@github.com:org/repo.git && npm i semver@7.2.2",
    "contact: user@example.com",
    'type Digit = 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9',
    "SUPPORT_PHONE=+216 98 452 117\nTIMEOUT=1734567890",
])
def test_dev_profile_leaves_code_alone(code):
    found = values(code)
    assert all("98 452 117" in v for v in found), found   # only the real phone in the last case


@pytest.mark.parametrize("text,expected", [
    ("phone_number = 98452117", "98452117"),
    ("CIN 08452196", "08452196"),
    ("رقم الهوية 1012345674", "1012345674"),
    ("جوالي 0551234567", "0551234567"),
    ("Emirates ID 784-1990-1234567-6", "784-1990-1234567-6"),
    ("Call 415-555-0132", "415-555-0132"),
    ("STRIPE_KEY=sk_live_51HxYzAbCdEfGhIjKlMnOp", "sk_live_51HxYzAbCdEfGhIjKlMnOp"),
    ("the secret = OtHWnsCGRlrwZbqcab", "OtHWnsCGRlrwZbqcab"),
    ("IBAN TN5910006035183598478831", "TN5910006035183598478831"),
    ("Contact: Karim Belkacem", "Karim Belkacem"),
])
def test_dev_profile_keeps_real_values(text, expected):
    assert any(expected in v for v in values(text)), values(text)


def test_salaries_are_masked_when_asked(monkeypatch):
    text = "Salaire brut : 2 850 €, CNSS : 1 450,750 DT"
    monkeypatch.delenv("HIDE_SALARIES", raising=False)
    assert core.find(text, "dev") == []
    monkeypatch.setenv("HIDE_SALARIES", "1")
    assert [e.value for e in core.find(text, "dev")] == ["2 850", "1 450,750"]
    # a phone or a card for detect(), and nothing for this profile: still what Sana earns
    table = "Nom\tBrut\tCNSS\tNet\nSana\t1450.500\t140.408\t1190.250\nMehdi\t98452.117\t22450.750\t1190"
    for prof in ("dev", "full"):
        shown = list(table)
        for e in core.find(table, prof):
            shown[e.start:e.end] = "x" * (e.end - e.start)
        assert not [c for c in shown if c.isdigit()], "".join(shown)


def test_salaries_of_a_table_that_is_json(monkeypatch, state):
    """A database tool answers with rows, and the pay stands in a number and not in a text."""
    people = [{"nom": "Karim Haddad", "cin": "08452196", "salaire": 1450.5}, {"nom": "Ines Mabrouk", "cin": "07451236", "salaire": 2100}]
    monkeypatch.delenv("HIDE_SALARIES", raising=False)
    with core.open_vault("off") as v:
        shown, _ = core.mask_value(people, v, "dev")
    assert [row["salaire"] for row in shown] == [1450.5, 2100] and all(row["cin"].startswith("[DM_NATID_") for row in shown)
    monkeypatch.setenv("HIDE_SALARIES", "1")
    with core.open_vault("on") as v:
        shown, _ = core.mask_value(people, v, "dev")
        assert [row["salaire"] for row in shown] == ["[DM_AMOUNT_1]", "[DM_AMOUNT_2]"] and all(row["cin"].startswith("[DM_NATID_") for row in shown)
        assert v.restore("[DM_AMOUNT_1] + [DM_AMOUNT_2]")[0] == "1450.5 + 2100"


def test_a_known_number_beside_a_wage_goes_whole(monkeypatch, state):
    """The account is known from an earlier message; the wage right behind it is no reason to leave it."""
    monkeypatch.setenv("HIDE_SALARIES", "1")
    with core.open_vault("s2") as v:
        v.mask("RIB : 08 006 0123456789012 34", "dev")
        out, _ = v.mask("Virements de salaire novembre :\nRim Bouzid 08 006 0123456789012 34 535,000 DT", "dev")
    assert "0123456789012" not in out and "535,000" not in out, out


def test_full_profile_also_masks_places():
    t = "Livraison au 12 rue de Marseille, Tunis"
    assert not any(e.type == "LOC" for e in core.find(t, "dev"))
    assert any(e.type == "LOC" for e in core.find(t, "full"))


# ------------------------------------------------------------ vault

def test_same_value_same_placeholder_across_calls_and_restore(state):
    with core.open_vault("s1") as v:
        a, _ = v.mask("DB_PASSWORD=Tunis2026!xK")
    with core.open_vault("s1") as v:
        b, n = v.mask("again: password: Tunis2026!xK, and IBAN TN5910006035183598478831")
        back, k = v.restore("PASS=[DM_SECRET_1] [DM_SECRET_99]")
    assert a == "DB_PASSWORD=[DM_SECRET_1]" and "[DM_SECRET_1]" in b and "[DM_IBAN_1]" in b and n == 2
    assert back == "PASS=Tunis2026!xK [DM_SECRET_99]" and k == 1
    vault = next(state.glob("vault-*.json"))
    assert stat.S_IMODE(vault.stat().st_mode) == 0o600
    core.drop_vault("s1")
    assert not list(state.glob("vault-*"))


def test_sessions_do_not_share_values():
    with core.open_vault("a") as v:
        v.mask("password: Tunis2026!xK")
    with core.open_vault("b") as v:
        assert v.restore("[DM_SECRET_1]") == ("[DM_SECRET_1]", 0)


def test_parallel_hooks_lose_nothing(state):
    secrets = [f"DB_PASSWORD=Pa55word!{i:02d}x" for i in range(8)]
    events = [{"hook_event_name": "PostToolUse", "session_id": "par", "tool_name": "Bash",
               "tool_response": {"stdout": s, "stderr": "", "interrupted": False, "isImage": False}} for s in secrets]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(hook, events))
    tags = json.loads(next(state.glob("vault-par.json")).read_text())["tags"]
    assert len(tags) == 8 and len(set(tags.values())) == 8


# ------------------------------------------------------------ Claude Code hooks

def test_post_tool_use_masks_and_keeps_the_shape():
    out = hook({"hook_event_name": "PostToolUse", "session_id": "cc", "tool_name": "Read",
                "tool_response": {"type": "text", "file": {"filePath": "/app/.env", "numLines": 3,
                                  "content": "KEY=sk-ant-api03-abcdEFGH1234ijklMNOP5678qrst\nPORT=8080\nTS=1734567890"}}})
    new = out["hookSpecificOutput"]["updatedToolOutput"]
    assert new["file"]["filePath"] == "/app/.env" and new["file"]["numLines"] == 3
    assert new["file"]["content"] == "KEY=[DM_SECRET_1]\nPORT=8080\nTS=1734567890"


def test_post_tool_use_clean_output_is_untouched():
    assert hook({"hook_event_name": "PostToolUse", "session_id": "cc", "tool_name": "Bash",
                 "tool_response": {"stdout": "266 passed in 12.3s", "stderr": ""}}) is None


def test_post_tool_use_fails_closed(tmp_path):
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("")
    out = hook({"hook_event_name": "PostToolUse", "session_id": "cc", "tool_name": "Bash",
                "tool_response": {"stdout": "DB_PASSWORD=Tunis2026!xK", "stderr": "", "interrupted": False}},
               DATAMUZZLE_STATE_DIR=str(blocker / "x"))
    new = out["hookSpecificOutput"]["updatedToolOutput"]
    assert "Tunis2026" not in json.dumps(new) and new["stdout"].startswith("[DataMuzzle: output withheld")
    assert new["interrupted"] is False and new["stderr"] == ""


def test_pre_tool_use_restores_writes_not_shell():
    hook({"hook_event_name": "PostToolUse", "session_id": "w", "tool_name": "Read",
          "tool_response": {"content": "DB_PASSWORD=Tunis2026!xK"}})
    out = hook({"hook_event_name": "PreToolUse", "session_id": "w", "tool_name": "Edit",
                "tool_input": {"file_path": "/app/.env", "old_string": "DB_PASSWORD=[DM_SECRET_1]",
                               "new_string": "DB_PASSWORD=[DM_SECRET_1]\nDB_USER=app"}})
    assert out["hookSpecificOutput"]["updatedInput"] == {
        "file_path": "/app/.env", "old_string": "DB_PASSWORD=Tunis2026!xK",
        "new_string": "DB_PASSWORD=Tunis2026!xK\nDB_USER=app"}
    bash = {"hook_event_name": "PreToolUse", "session_id": "w", "tool_name": "Bash",
            "tool_input": {"command": "psql -p [DM_SECRET_1]"}}
    assert hook(bash) is None
    assert hook(bash, DATAMUZZLE_RESTORE_SHELL="1")["hookSpecificOutput"]["updatedInput"]["command"] == "psql -p Tunis2026!xK"


def test_prompt_with_personal_data_is_stopped_with_a_masked_copy():
    out = hook({"hook_event_name": "UserPromptSubmit", "session_id": "p",
                "prompt": "عميلنا سامي الجريدي رقم هاتفه 22 145 789 وحسابه TN5910006035183598478831"})
    assert out["decision"] == "block" and out["hookSpecificOutput"]["suppressOriginalPrompt"] is True
    assert "TN59" not in out["reason"] and "[DM_IBAN_1]" in out["reason"] and "[DM_PHONE_1]" in out["reason"]
    assert hook({"hook_event_name": "UserPromptSubmit", "session_id": "p", "prompt": "refactor the auth module"}) is None
    assert hook({"hook_event_name": "UserPromptSubmit", "session_id": "p", "prompt": "IBAN TN5910006035183598478831"},
                DATAMUZZLE_PROMPT="off") is None


def test_session_start_end_and_disable(state):
    ctx = hook({"hook_event_name": "SessionStart", "session_id": "x"})["hookSpecificOutput"]["additionalContext"]
    assert "[DM_SECRET_1]" in ctx
    hook({"hook_event_name": "PostToolUse", "session_id": "x", "tool_response": {"stdout": "password: Tunis2026!xK"}})
    assert list(state.glob("vault-x.json"))
    hook({"hook_event_name": "SessionEnd", "session_id": "x"})
    assert not list(state.glob("vault-x.*"))
    assert hook({"hook_event_name": "PostToolUse", "session_id": "x", "tool_response": {"stdout": "password: Tunis2026!xK"}},
                DATAMUZZLE_DISABLE="1") is None


def test_plugin_manifests_point_at_real_files():
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert market["plugins"][0]["name"] == plugin["name"] == "datamuzzle"
    hooks = json.loads((ROOT / plugin["hooks"]).read_text())["hooks"]
    for entries in hooks.values():
        for h in entries[0]["hooks"]:
            assert h["args"][-1].replace("${CLAUDE_PLUGIN_ROOT}/", "") == "integrations/claude-code/hook.py"
    assert json.loads((ROOT / "package.json").read_text())["exports"]["./server"] == "./integrations/opencode/server.ts"


# ------------------------------------------------------------ OpenCode bridge and benchmark

def cli(req: dict):
    return subprocess.run([sys.executable, "-I", str(CLI)], input=json.dumps(req), capture_output=True, text=True,
                          timeout=60)


def test_cli_mask_restore_drop():
    r = json.loads(cli({"op": "mask", "session": "oc", "texts": ["IBAN TN5910006035183598478831", "hello"]}).stdout)
    assert r == {"texts": ["IBAN [DM_IBAN_1]", "hello"], "count": 1}
    r = json.loads(cli({"op": "restore", "session": "oc", "texts": ["to [DM_IBAN_1]"]}).stdout)
    assert r["texts"] == ["to TN5910006035183598478831"]
    assert cli({"op": "nope"}).returncode == 1


def test_agent_bench_holds():
    r = subprocess.run([sys.executable, str(ROOT / "bench" / "run_agent_bench.py")], capture_output=True, text=True,
                       timeout=300)
    assert "CAUGHT: 52/52" in r.stdout and "CLEAN LINES FLAGGED: 0/8" in r.stdout, r.stdout
