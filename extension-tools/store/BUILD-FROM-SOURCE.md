# DataMuzzle: building the add-on from this source

Everything in the package is readable source and is used as it stands, except three files. `extension/detector/detector.js` and
`extension/detector/table-rules.js` are written from Python rules by `extension-tools/py2js.py`. `manifest.json` is written by
`extension-tools/build.py`, which adds what only Firefox needs. Both scripts are part of this project.

**Needed:** any system with Python 3.13 and Node.js 22 (no Python or npm package is installed, no network is used). Built by us on Ubuntu 24.04.

```bash
python3 extension-tools/py2js.py          # writes the two generated files from gateway/ and integrations/
python3 extension-tools/build.py --pack   # writes dist/datamuzzle-firefox-<version>.zip
```

The files in this zip are those of the uploaded add-on, byte for byte.

**Third-party library:** PDF.js 6.5.438 by Mozilla, unmodified, in `extension/vendor/pdfjs/`. The two files come from `legacy/build/` of the official
npm package `pdfjs-dist`: <https://www.npmjs.com/package/pdfjs-dist/v/6.5.438>. Its source: <https://github.com/mozilla/pdf.js/tree/v6.5.438>.

Public repository: <https://github.com/hakhak764/DataMuzzle>
