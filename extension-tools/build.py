"""Write the parts of extension/ that are derived, and pack it.

    python extension-tools/build.py           # manifest.json, icons, _locales
    python extension-tools/build.py --check   # fail if a committed file is stale (CI)
    python extension-tools/build.py --pack    # dist/: the package for Chrome, the one for Firefox (computer and Android), and the source that Mozilla asks for

The site list lives in extension/content/sites.js only; the manifest's addresses are generated from it, so the permissions
the browser asks for can never be wider than the sites the code knows.
"""
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "extension"
VERSION = "0.1.0"
CONTENT = ["detector/runtime.js", "detector/detector.js", "detector/table-rules.js", "detector/tables.js", "core/placeholder.js", "core/strings.js", "core/settings.js", "core/vault.js", "core/named.js", "core/people.js", "core/reading.js", "core/plan.js", "core/titles.js", "core/document.js",
           "content/sites.js", "ui/fox.js", "content/editor.js", "content/pill.js", "content/replies.js", "content/documents.js", "content/files.js", "content/main.js"]
DESCRIPTION = {
    "en": "Hides names, phones, IDs, bank details and keys before your message reaches ChatGPT, Claude, Gemini and more. All on your device.",
    "fr": "Masque noms, téléphones, identités, comptes et clés avant ChatGPT, Claude, Gemini et d'autres. Tout reste sur votre appareil.",
    "ar": "يخفي الأسماء والهواتف والهويّات والحسابات وكلمات السرّ قبل أن تصل رسالتك إلى ChatGPT وClaude وGemini وغيرها. كلّ شيء على جهازك.",
}


def sites() -> list[dict]:
    code = ("globalThis.DataMuzzle = {}; await import(process.argv[1]); "
            "console.log(JSON.stringify(DataMuzzle.sites.SITES.map(({ name, hosts, path }) => ({ name, hosts, path }))));")
    out = subprocess.run(["node", "--input-type=module", "-e", code, (EXT / "content/sites.js").as_uri()], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def manifest(browser: str = "chrome") -> dict:
    listed = sites()
    for s in listed:
        for h in s["hosts"]:
            if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", h):
                raise SystemExit(f"{h}: write an exact host name, no wildcard")
    matches = [f"https://{h}{s.get('path') or ''}/*" for s in listed for h in s["hosts"]]
    origins = sorted({f"https://{h}/*" for s in listed for h in s["hosts"]})
    m = {
        "manifest_version": 3,
        "name": "DataMuzzle",
        "description": "__MSG_description__",
        "default_locale": "en",
        "version": VERSION,
        "homepage_url": "https://github.com/hakhak764/DataMuzzle",
        "icons": {str(n): f"icons/icon-{n}.png" for n in (16, 32, 48, 128)},
        "permissions": ["storage"],
        "background": {"service_worker": "background/worker.js"},
        "action": {"default_title": "DataMuzzle", "default_popup": "ui/panel.html", "default_icon": {str(n): f"icons/icon-{n}.png" for n in (16, 32, 48)}},
        "options_ui": {"page": "ui/options.html", "open_in_tab": True},
        "content_scripts": [{"matches": matches, "js": CONTENT, "css": ["content/marks.css"], "run_at": "document_start"},
                            {"matches": matches, "js": ["content/inputs.js"], "run_at": "document_start", "world": "MAIN"}],
        "web_accessible_resources": [{"resources": ["ui/panel.html", "reader/reader.html"], "matches": origins}],
        "content_security_policy": {"extension_pages": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'none'; "
                                                       "form-action 'none'; base-uri 'none'; object-src 'none'"},
    }
    if browser == "chrome":
        m["minimum_chrome_version"] = "125"
        m["incognito"] = "split"
    else:
        m["background"] = {"scripts": ["background/worker.js"]}
        m["browser_specific_settings"] = {"gecko": {"id": "datamuzzle@hakhak764.github.io", "strict_min_version": "140.0",
                                                    "data_collection_permissions": {"required": ["none"]}},
                                          "gecko_android": {"strict_min_version": "142.0"}}
    return m


def outputs() -> dict[Path, str]:
    dump = lambda x: json.dumps(x, ensure_ascii=False, indent=2) + "\n"   # noqa: E731
    out = {EXT / "manifest.json": dump(manifest())}
    for lang, text in DESCRIPTION.items():
        if len(text) > 132:
            raise SystemExit(f"{lang}: the store allows 132 characters, this has {len(text)}")
        out[EXT / "_locales" / lang / "messages.json"] = dump({"description": {"message": text}})
    return out


def zipped(target: Path, files: dict[str, bytes]) -> Path:   # same input, same bytes
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    return target


def pack_source(dist: Path) -> Path:
    """Mozilla builds the add-on again from this, because detector.js is generated from the Python rules. No tests, no test files."""
    files = [p for folder in ("extension", "gateway", "integrations") for p in (ROOT / folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts and (folder == "extension" or p.suffix in (".py", ".txt", ".json", ".md") or p.name == "LICENSE")]
    files += [ROOT / "LICENSE", ROOT / "extension-tools/build.py", ROOT / "extension-tools/py2js.py", ROOT / "extension-tools/make_icons.py", ROOT / "extension-tools/store/BUILD-FROM-SOURCE.md"]
    out = {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in files}
    out["README.md"] = (ROOT / "extension-tools/store/BUILD-FROM-SOURCE.md").read_bytes()
    return zipped(dist / f"datamuzzle-source-{VERSION}.zip", out)


def pack() -> list[Path]:
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    made = [pack_source(dist)]
    for browser in ("chrome", "firefox"):
        files = {f.relative_to(EXT).as_posix(): f.read_bytes() for f in EXT.rglob("*") if f.is_file()}
        files["manifest.json"] = json.dumps(manifest(browser), ensure_ascii=False, indent=2).encode()
        made.append(zipped(dist / f"datamuzzle-{browser}-{VERSION}.zip", files))
    return made


if __name__ == "__main__":
    stale = [p for p, text in outputs().items() if not p.exists() or p.read_text(encoding="utf-8") != text]
    if "--check" in sys.argv:
        if stale:
            raise SystemExit("out of date: " + ", ".join(str(p.relative_to(ROOT)) for p in stale) + " (run python extension-tools/build.py)")
        print("manifest and locales are up to date")
    else:
        for p, text in outputs().items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        if "--pack" in sys.argv:
            for p in pack():
                print(f"{p.relative_to(ROOT)}  {p.stat().st_size // 1024} KB")
