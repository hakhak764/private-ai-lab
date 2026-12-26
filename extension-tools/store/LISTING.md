# Store listing (draft, not submitted)

Texts for the Chrome Web Store, Edge Add-ons and addons.mozilla.org. Packages: `python extension-tools/build.py --pack`, or the
`packages` artifact of the latest [extension workflow](https://github.com/hakhak764/DataMuzzle/actions/workflows/extension.yml) run.
Submitting needs the publisher's own developer account.

**Signed by Mozilla without a listing** (what a phone needs): on addons.mozilla.org choose "On your own", upload
`datamuzzle-firefox-<version>.zip`, tick Firefox and Firefox for Android, answer "yes" to the question about source code and upload
`datamuzzle-source-<version>.zip`. If there is a box for reviewers, paste the note below. Mozilla sends an email when the signed
file is ready.

## Name and summary

**DataMuzzle**

The summary (132 characters at most) is in the package, in English, French and Arabic: `extension/_locales/`.

## Description

Write to AI chats without handing over the private parts.

DataMuzzle looks for names, phone numbers, emails, ID numbers, bank details, passwords and keys in your message. When you send,
each one becomes a tag such as [PHONE_KQT1]. The AI answers with the tags, and you read the answer with your real values in a window
the website can't look into.

- Works on ChatGPT, Gemini, Claude, DeepSeek, Grok, Copilot, Perplexity, Meta AI, Muse, Qwen, Duck.ai, Kimi, Le Chat, Poe and HuggingChat
- Reads Arabic, French and English, and the ID, phone and bank formats of the Maghreb, Egypt, the Levant and the Gulf, among others
- Checks text, Excel, Word and PDF files before you upload them and offers a masked copy
- If something can't be hidden, the message is stopped and you are told
- No account, no server, no tracking: everything happens on your device
- Open source

Know its limits: it misses some names, mostly rare ones. While you type, the site can already read its own message box. Pictures,
scans and voice are not checked. Read your message before you send it.

## Single purpose

Hide private data in messages typed into AI chat sites, and show the answers with the real values to the user.

## Why each permission

| permission | reason |
|---|---|
| `storage` | Settings; and, in memory only, which tag stands for which value, so that an answer can still be read after a page reload |
| Access to the listed chat sites | To read the message box before sending, replace private values in it, and find DataMuzzle's tags in the answers. One exact address per site, no wildcard |
| Remote code | None. Every script is in the package |

## Data use disclosure

Collects nothing, sells nothing, shares nothing. All answers in the "data usage" form are "no". Privacy policy:
<https://github.com/hakhak764/DataMuzzle/blob/main/docs/EXTENSION_PRIVACY.md>

## Note for reviewers

`extension/detector/detector.js` is generated from the Python rules in `gateway/` by `extension-tools/py2js.py`. It is not minified.
`extension/vendor/pdfjs/` is Mozilla's PDF.js 6.5.438, the published `legacy/build/*.min.mjs` of the npm package `pdfjs-dist`, unchanged.
To rebuild the package from the source zip: its README.md, two commands. To try the extension: open any listed site, type
`Call Mr Karim Haddad on +974 5512 3456` and press Enter; the message goes out as `Call Mr [NAME_…] on [PHONE_…]`.

## Pictures

`docs/assets/extension/`, taken from the running extension on a neutral stand-in page: `npm run screens` in `extension-tools/`.
Every name and number in them is invented.
