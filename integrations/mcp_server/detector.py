"""Runs the detector (worker.py) in its own process, with a time limit. Any failure means "not checked", never "clean"."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import anyio

WORKER = Path(__file__).resolve().with_name("worker.py")
TIMEOUT_SECONDS = 45   # below the 60 seconds many MCP clients wait for an answer
# What the detector process needs to start. The rest of the environment (API keys included) stays out.
_PASSED_ON = ("SYSTEMROOT", "LD_LIBRARY_PATH", "TAGGER_MODEL", "HIDE_SALARIES")


class NotChecked(Exception):
    """The text could not be checked. The message is safe to show: it never quotes the text."""


@dataclass(frozen=True)
class Found:
    spans: list[tuple[str, int, int]]   # (type, start, end), in order, not overlapping
    injection: bool                     # reads like instructions to an AI (keyword check)


def _environment() -> dict[str, str]:
    env = {k: os.environ[k] for k in _PASSED_ON if k in os.environ}
    if terms := os.environ.get("TERMS_DIR"):
        folder = Path(terms).expanduser()
        if not any((folder / name).is_file() for name in ("_all.txt", "mcp.txt")):
            raise NotChecked("TERMS_DIR is set, but that folder has no _all.txt or mcp.txt, so nothing was returned.")
        env["TERMS_DIR"] = str(folder)
    return env


async def find(texts: list[str], profile: str, known: list[tuple[str, str]] = ()) -> list[Found]:
    request = json.dumps({"texts": texts, "profile": profile, "known": list(known)}).encode("ascii")
    env = _environment()
    try:
        with anyio.fail_after(TIMEOUT_SECONDS):
            done = await anyio.run_process([sys.executable, "-I", "-S", "-X", "utf8", str(WORKER)], input=request,
                                           stderr=subprocess.DEVNULL, check=False, env=env)
    except TimeoutError:
        raise NotChecked(f"The check took more than {TIMEOUT_SECONDS} seconds, so nothing was returned. "
                         "Try a smaller part of the text.") from None
    except OSError:
        raise NotChecked("The detector could not start, so nothing was returned.") from None
    if done.returncode == 3:
        raise NotChecked("A detection layer that is switched on (TAGGER_MODEL) did not run, so nothing was returned.")
    if done.returncode != 0:
        raise NotChecked("The detector stopped with an error, so nothing was returned.")
    results = json.loads(done.stdout)["results"]
    if len(results) != len(texts):
        raise NotChecked("The detector gave an incomplete answer, so nothing was returned.")
    for text, r in zip(texts, results):
        ends = [0, *(e for _, _, e in r["spans"])]
        if any(not last <= s < e <= len(text) for (_, s, e), last in zip(r["spans"], ends)):   # in order, inside the text
            raise NotChecked("The detector gave a wrong answer, so nothing was returned.")
    return [Found([(str(k), int(s), int(e)) for k, s, e in r["spans"]], bool(r["injection"])) for r in results]
