import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bench"))
import attack_replay  # noqa: E402


def test_gates_hold_today(capsys):
    assert attack_replay.main() == 0
    assert "all gates hold" in capsys.readouterr().out


def test_gate_fails_on_new_bypass(monkeypatch, capsys):
    real = attack_replay.run

    def fake(script):
        out = real(script)
        return out.replace("health only", "health only; phone in base64") if script == "redteam.py" else out
    monkeypatch.setattr(attack_replay, "run", fake)
    assert attack_replay.main() == 1
    assert "new bypass" in capsys.readouterr().out
