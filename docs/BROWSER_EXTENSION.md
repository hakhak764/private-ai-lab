# DataMuzzle for your browser

Write to ChatGPT, Claude, Gemini or twelve other AI chats as usual. When you send, DataMuzzle swaps names, phones, IDs, bank
details and passwords for placeholders. The AI answers with the placeholders, and you read the answer with the real values,
in a window the website can't look into.

![A message with four private values, the panel that lists them, and what the site gets](assets/extension/en-2-panel.png)

Everything runs on your device. The extension has no server and never connects to the internet.
[Privacy policy](EXTENSION_PRIVACY.md)

## What happens, step by step

| | |
|---|---|
| **You write.** Private values are underlined, and the pill by the box counts them. Its padlock is shut: you are protected. | ![Writing a message](assets/extension/en-1-write.png) |
| **You send.** Each value becomes a placeholder such as `[PHONE_KQT1]`, then the message goes. If anything can't be hidden, the message is stopped. | ![The message as sent, and the answer](assets/extension/en-3-answer.png) |
| **You read.** The answer opens with your real values in it, ready to copy. | ![The answer with real values](assets/extension/en-4-real.png) |

Pasted text is masked before the site receives it. Click the pill to see what is hidden, to let the site see one value, or to
switch DataMuzzle off for this site. If the rules missed something, select it in the box and press **Hide selection**. Words
you never want to send (a client, a project) go in the settings.

In Arabic, right to left:

![An Arabic message and its panel](assets/extension/ar-2-panel.png)

## Install it

It is not in a store yet. To try it from this repository:

**Chrome, Edge, Brave and other Chromium browsers (125 or later), on a computer**

1. Download this repository (green **Code** button, **Download ZIP**) and unzip it.
2. Open `chrome://extensions` and switch on **Developer mode**.
3. Press **Load unpacked** and choose the `extension` folder.

**Firefox (140 or later):** run `python extension-tools/build.py --pack`, open `about:debugging#/runtime/this-firefox`, press
**Load Temporary Add-on** and choose `dist/datamuzzle-firefox-0.1.0.zip`. Firefox removes it when it closes; a permanent
install needs a copy signed by Mozilla.

**On an Android phone:** in Firefox, see [below](#on-a-phone).

There is no build step for this: the files in `extension/` are the files that run. One library comes with them, unmodified: Mozilla's
[PDF.js](https://mozilla.github.io/pdf.js/) 6.5.438, which reads PDF files.

## On a phone

On Android it runs in **Firefox** (142 or later). Chrome on Android takes no extensions. It guards the chat sites opened in Firefox; the
ChatGPT, Claude or Gemini **apps** are out of its reach, so write in the browser. On an iPhone it does not run.

Firefox takes only copies signed by Mozilla. Signing does not list the extension in the store: the publisher uploads the package under
"On your own" and gets a signed file back ([Mozilla's description](https://extensionworkshop.com/documentation/publish/signing-and-distribution-overview/)).
No signed copy has been made yet. Once there is one:

1. Download the signed file with another browser, such as Chrome. A tap on it inside Firefox for Android does not install it.
2. In Firefox: **⋮**, **Settings**, at the bottom **About Firefox**. Tap the Firefox logo five times, then go back once.
3. In the settings there is now **Install extension from file**. Choose the file, press **Add**.

A new version is installed the same way: a copy from a file does not update itself.

Then open a chat site in Firefox and look for **Protected** above the message box before you write. If the site's own app is on the phone, a
link to the site may open the app instead: the word is missing there. To open the settings or the panel: **⋮**, **Extensions**,
**DataMuzzle**.

What is different there:

- **The keyboard is part of it.** A phone keyboard keeps the last word open until the next space, and its Enter is not an ordinary key press.
  Both are handled: the word is closed and hidden before the message goes. The keyboard's own clipboard counts as pasting.
  Tried with Google's keyboard (Gboard). Others, such as Samsung's or SwiftKey, were not tried.
- **What you type passes through the keyboard app** before it reaches the browser. DataMuzzle can't see or change what that app does with it.
- **Android closes apps it needs room for.** Then the list of hidden values is gone, as when you close the browser, and older answers keep
  their placeholders.
- **Private tabs** are not guarded unless you allow it when you add the extension.
- **Hide selection needs a selection,** and in some message boxes a long press selects nothing. In our test that was so without the
  extension too. The way round it: write the word under **Always hide these words** in the settings.
- **A screen reader** may not find the pill. **⋮**, **Extensions**, **DataMuzzle** opens the same panel.

## Where it works

| site | why it is on the list |
|---|---|
| ChatGPT, Gemini, Claude, DeepSeek, Grok, Copilot, Perplexity, Meta AI, Muse | the most visited AI chats in the world, [Similarweb, November 2026](https://www.similarweb.com/top-websites/ai-chatbots-and-tools) |
| Qwen, Duck.ai, Kimi, Le Chat (Mistral), Poe | next general-purpose chats on the same list |
| HuggingChat | not on that list; used by people who work with open models |

Role-play sites on the list (Character.AI, PolyBuzz) were left out. The extension can only run on these addresses: they are
written one by one in the manifest, with no wildcard.

Adding a site is one entry in [`extension/content/sites.js`](../extension/content/sites.js), then
`python extension-tools/build.py`, which writes the manifest from it.

## What it catches, and what it misses

The rules are DataMuzzle's own detector, so [BENCHMARK.md](../BENCHMARK.md) applies: on public news text the rules alone miss
about half of the Arabic sentences and a third of the French sentences that hold a name or a place.

On our own labelled sets, which we wrote ourselves and are therefore optimistic (`node extension-tools/measure.mjs`):

| | hidden in full |
|---|---|
| phones, emails, IDs, bank details, secrets | 203 of 209 |
| names of people | 343 of 384 |
| messages with nothing private that were flagged anyway | 4 of 159 |

We wrote those texts ourselves. The number to go by is for texts the rules have never seen. Five times a separate reviewer (an AI)
wrote new ones before reading the code: exports of password managers, `.env` files, chats, payslips, salary lists, medical notes. Of
their private values, 200 of 261, 381 of 477, 263 of 324, 294 of 353 and 288 of 325 were hidden: four in five, in the last round nearly nine in ten. What a
rule could catch was fixed after each round. Expect about that on your own texts, and read before you send.

Known limits:

- **Rare names get through.** Read your message before you send it; that is what the underlines are for. French surnames in capitals
  are found beside a common first name (LEFEBVRE Julien), after a word about pay (la paie de MARTIN, 421000 MARTIN), or in a column or
  list of them, not alone in a sentence. A first name without a surname gets through.
- **Illness, pregnancy, a garnished salary** and the like are not values, and nothing warns you about them. With the name hidden the
  site still reads them.
- **Tables are read by their column titles.** Under a title such as Password, Phone, "Mot de passe" or "رقم الهاتف" every cell is hidden,
  whether the columns are split by tabs, commas, semicolons, `|` or a run of spaces. Without a title row, or with columns one space
  apart, only the usual rules apply, and a password that is a plain word stays visible.
- **A password needs its name beside it**, or above it in a table: `Password: sunflower`, `DB_PASS=sunflower`,
  `<password>sunflower</password>`, `--password sunflower`. "ada:sunflower" and "Gmail / nadia / sunflower"
  say nowhere that it is a password, and it stays visible. In code, `password = user_password` is taken for the name of a variable.
- **Too much is hidden at times.** In doubt about a password, it is hidden: "Password: tomorrow" loses its last word. An eight-digit
  account or order number can be taken for a phone number, and a word with a capital for a name. In 1,500 files of
  source code that mention passwords or tokens, half a percent of the characters were hidden. Click the pill to let a value through.
- **While you type, the site can read its own box.** Hiding happens on paste and on send. Some sites save drafts or suggest
  endings while you type.
- **Cities and countries stay visible** unless you turn that on: "restaurants in Tunis" has to stay a useful question. A small
  town can still be taken for a name. Street addresses are hidden when they have a number and a usual kind of street.
- **Files** have limits of their own, [below](#files). Upload buttons that use the newer file-picker API can't be watched.
- **Voice and live screen sharing** are not covered.
- **The clipboard.** A site you once allowed to read your clipboard can read an answer you copy from the panel.
- **A site that attacks its own users** can put guesses into its message box, or on your clipboard, and learn, when you press Enter,
  click its Send button or paste, whether one of them equals a value you hid: 10,000 words and 300 labelled values
  of each kind at first, then ten words and one value a second, more with several tabs open; what it tried
  before costs nothing on a value you hide later. That is a lot for a birth date or a
  common name, and very little for a password or an ID number. For the private words in your settings there is no such limit, because they are hidden however long a text is: a
  list of company names, and one press, tells such a site which of them you hide. It can do neither without your key press or click. In Firefox it can also cover the panel, and so get a click on "Let the site see it" that was
  meant for something else.
- **Very long texts stand alone.** For the same reason, a text with more than 300 names, or 300 numbers of a kind, gets placeholders
  that no other text shares: ask about a long list by its row rather than by a name. After 10,000 words, in one text or
  in several within a few minutes (a number written in groups counts as several), a value hidden earlier is not recognised without its label; a note tells you.
- **Short values need their label every time.** A PIN or a staff number of fewer than six characters is hidden beside its name, and not
  when it comes back alone.
- **What doesn't pass the message box** is not checked: a question sent through the address bar or a search shortcut, a voice message.
- **Links in an answer keep their placeholders.** A real value filled into a web address would go out with one click, so
  `https://…?q=[PHONE_KQT1]` stays as it is, with a note. Commands and code are another matter: `curl https://… -d [PHONE_KQT1]` is
  filled in like any text. Read them before you run them.
- **Copy gives you the real values.** Look at where you paste them: an answer can be written to talk you into pasting them elsewhere.
- **Context can identify someone** even with the name hidden. "The mayor of [ADDRESS_KQT1]" is still one person.

If a site changes its page so that the message box can't be found, the pill says "No message box here". If you type somewhere
DataMuzzle can't read, such as a frame that sits where a message box sits, a red warning says you are not protected. Upload buttons
inside a frame or a sealed part of the page can't be watched.

## Files

Choose a file, drop it or paste it, and it is held until it has been read, on your device. Then you decide: a masked copy, the file as it
is, or no upload. Your own file is never changed.

| file | what happens |
|---|---|
| Excel (`.xlsx`, `.xlsm`) | always a question. The copy is a new Excel file: the cells you can see, with the results of formulas, percentages and currencies |
| Word (`.docx`, `.docm`) | always a question. The copy is a new Word file: the text, the numbers of lists and the tables, without the layout |
| PDF | always a question. The copy is a text file with its words and what is typed into its form fields; columns are split by tabs |
| CSV, TXT, JSON, code and similar, up to 1 MB | a question if private values are found. The copy is the same text, masked |
| Scans, PDFs whose letters can't be read, files with a password, damaged or very large files, `.xls`, `.doc`, `.xlsb`, OpenDocument, PowerPoint, RTF, mails with coded text, archives, and any file whose kind we don't know | held. The window says that the file could not be checked, and why. It goes only if you say so |
| Folders dropped on the page | stopped, with a note |
| Pictures, sound, video | the file goes as it is, at once. A note says that it was not checked |

The copy is written from the checked text alone, so what was not checked is not in it: hidden sheets, rows and columns, values under
merged cells, comments, headers and footers, deleted text and earlier versions, macros, pictures and charts, links, lists to choose from,
data from other files, the author and other properties. The window names what it found of these, because the file as it is would give them
to the site. That list is not complete: a file can hold more than we know how to look for. This is why there is a question even when
nothing private was found.

What to know before you trust it:

- **It misses names here too**, as in messages: in a sentence, in a column without a title, or under a title the rules don't know. Logins
  are not hidden.
- **Strange layouts can confuse it.** On 4,500 random sheets made for this test, with two or three tables beside, below or against each
  other, 4 of some 71,000 values under a known title were left. Real files can be stranger than ours.
- **Too much is hidden at times:** about 1 plain number in 100, 1 title in 200, a bare number of eight digits, and a single word below
  "Mot de passe" on a form.
- **It reads what the file says, not what you see.** Letters in white or under a black box are read and checked like the rest. Text in
  a picture is not read; the window says that there are pictures. A PDF can also be made so that it shows one letter and stores another.
- **The copy is plain.** Colours, fonts, column widths, charts and formulas are gone. In a PDF, columns printed over each other can run
  together: check the figures you rely on.
- **A PDF knows no tables.** Columns are found from where the letters stand. That works for the ways Excel, LibreOffice and most programs
  write a PDF. It can fail where a program draws no spaces and leaves less than the height of a letter between two columns, or prints a
  table as lines of typewriter text with one space between the columns: of our tables written that way, about 1 value in 20 stayed.
  A table that goes on over the page keeps its titles only if its columns stay where they were. Of long Excel lists printed as PDF, about
  4 values in 1,000 stayed.
- **Some things are not looked for:** vehicle plates, a place of birth, an address or a name that stands alone without a title, a login and
  its password side by side without a word that says so.
- **Arabic sentences are weaker than Arabic tables.** A name is found after a word such as "السيد"; without one it can stay.
  In an Arabic PDF whose lines are stretched to one width, words can come out in pieces: about 1 value in 10 stayed there.
- **Limits:** 25 MB, 1.5 million characters, 250,000 cells, 500 PDF pages, 40 seconds to read and 30 to check.

## How it was tested

- **Same detector as the gateway.** The JavaScript is compiled from the Python source by
  [`py2js.py`](../extension-tools/py2js.py), not rewritten. On every pull request both run on all benchmark lines, all test texts and
  6,000 randomly damaged texts, and must agree on every character. Before the first release they also agreed on 90,000 more. The
  reader of tables is a second copy of the one in the [MCP server](MCP.md): both run on 5,000 random tables on every pull request.
- **Real browser, stand-in pages.** The unpacked extension runs in Chromium against local pages built with the editors the
  sites use (ProseMirror, Quill, Lexical, React). For each of the 15 sites: Enter, the Send button, paste, Arabic, and reading
  the answer. A shorter run covers Firefox.
- **A phone, imitated.** Firefox for Android, the release Mozilla publishes, runs on Google's Android 14 emulator with Gboard, a screen of
  1080 × 2400 and the same stand-in pages. The test taps the screen and the keys: install from a file through Firefox's menus, an open word and
  Send, the keyboard's Enter, paste from Android's menu and from the keyboard, Excel, Word and PDF files from Android's file window, the panel with
  the keyboard open, a phone set to Arabic. A second run has Chromium pretend to be a phone, for all 15 sites, and a third plays a keyboard
  that misbehaves. **No physical phone was used**, and none of the sites' own mobile pages.
- **Not tested on the live sites.** The stand-in pages copy each site's kind of editor and button names, not the site itself.
  A real site can behave differently, and changes without notice. Please [report](https://github.com/hakhak764/DataMuzzle/issues) what
  you see.
- **Excel, Word and PDF files.** French and Arabic payroll and accounting files with invented people, written by openpyxl, python-docx,
  reportlab and LibreOffice, not by Excel or Word themselves; for PDF, tables were also drawn the ways other programs do it. They are read, masked, written and read again on every pull request, and
  chosen on the stand-in pages in Chromium and Firefox. Over several rounds, AI reviewers who had not written the code built hundreds more files to break
  it. What they found was fixed, each with a test, or is in the limits above. Also tried: zip bombs, damaged files, XML that defines entities, cells that
  contradict each other, and a page that attacks the frame the file is read in.
- **A hostile page.** Tests play a website that turns against the extension: made-up clicks, a sheet over the panel, a panel that
  slides under the pointer, a panel frame of its own, searching the page for hidden values, removing the overlay.

## Security design

What it defends: real values must not reach the site unless you choose it, even if the site's page tries to get them.

| risk | what is done about it |
|---|---|
| The site's scripts read a value shown on screen | Real values are drawn only in a page of the extension, in a frame. A closed shadow root is not enough: page scripts can search inside one with `window.find` or read it with "select all" |
| The site covers or moves the panel to trick you into clicking "Let the site see it" | The panel sits in the browser's top layer, and goes back above anything the page opens there. Its buttons work only once it has been in plain view, unmoved, for a third of a second, and after each click the browser is asked again whether anything covers it (IntersectionObserver v2). Clicks made by scripts are ignored. Firefox has no such check: there only the top layer protects, and a page can get above it |
| The site tests guesses against your hidden values or private words | Hiding starts only from a real key press or click, in a box that is on screen. The detector never reads what is behind a placeholder, only the text around it. Everything that is compared with hidden values, in a box, a paste or a file, is counted, across reloads too, and what is spent comes back slowly (private words are not counted, see the limits). How the guard reacts to the page's own events, and what it underlines or counts, never depends on hidden values, and on private words only right after your own key press |
| The site takes a file while you are still choosing | The file is taken out of the upload field at once and given back only after your choice. Upload fields an ordinary site never put on the page are covered too; a site that wants to can get round it |
| The site gets at a file while it is being read | Excel, Word and PDF files are taken apart in a hidden page of the extension, one per file, thrown away afterwards. The site can't see that page, and the file is handed over so that only a page of the extension can take it. If the site tears it out, reading stops and the file stays held |
| A file made to attack the reader | It is opened with what the browser has built in (zip, XML) and PDF.js, without scripts, network or `eval`. Sizes are counted while unpacking. What doesn't add up is refused, not guessed |
| The site rewrites its page to get ahead of the guard | The guard comes back, and a red alert says you are not protected there |
| The site opens the panel's page in a frame or tab of its own | Each frame the extension opens carries a one-time ticket. A frame without one is told nothing |
| The site's editor puts the original text back | After hiding, the text is read again once the editor has settled. If anything is still there, the message is stopped |
| The site sends on mouse down, touch or key up instead of click, or names its button in a language we don't know | While a press on any button beside the box is held, the site sees none of it; it is replayed once the text is clean |
| The site sends in a way nobody foresaw | When the box empties while a private value was still visible in it, and the value then shows in the conversation, a red alert says so |
| A fault in the extension itself | A key press or form that would send is stopped, and you are told |
| An old chat gets today's values | Placeholders carry a random code per page load, so `[PHONE_KQT1]` from last week matches nothing (two page loads share a code once in 8,000) |
| Values left on disk | They live in memory only, and are gone when the browser closes |
| The extension itself leaks | One permission (`storage`), exact addresses, no network (`connect-src 'none'`), no remote code, no `innerHTML`. One library, PDF.js, bundled and unmodified |

One small script, [`content/inputs.js`](../extension/content/inputs.js), runs among the page's own scripts so that every upload
field can be watched. It holds no value.

Before the first release, separate AI reviewers went through the code and its security in several rounds, and each round found real
leaks. They were fixed, most with a test, or are listed in the limits above. No person has audited it yet.

Out of reach: malware on your device, other extensions with access to the same pages, and what the site does with what it
receives. Found a way around it? [SECURITY.md](../SECURITY.md) says how to report it privately.

## Why JavaScript and not Rust

We measured both, with the detector compiled to JavaScript from the Python source, and the earlier
[Rust trial](https://github.com/hakhak764/DataMuzzle/pull/33) compiled to WebAssembly:

| | JavaScript | Rust, WebAssembly |
|---|---|---|
| size (compressed) | 100 KB (26 KB) | 1,470 KB (499 KB) |
| a short message | 0.08 ms | 0.24 ms |
| 10,000 characters dense with private data | 25 ms | 48 to 51 ms |
| same result as Python | 0 differences in 92,717 texts | 6 differences in 4,659 texts |
| in the browser | runs next to the message box | needs a looser security policy (`wasm-unsafe-eval`) and an extension frame or worker, so every check takes a detour |
| a new country format | added once, in Python; both versions follow | logic written twice |

(Node 22, one machine. The Rust trial predates some rules, so its numbers are if anything flattering.) The rules rely on
look-behind and look-ahead, which rule out Rust's fast regex engine.

## How it compares

Several extensions do this job. We read their pages on 23 December 2026 and did not run them, so this says what each is built
for, not how well it works.

| | DataMuzzle | [Prompt Privacy Shield](https://github.com/roolsec/prompt-privacy-shield) | [ChatWall](https://github.com/ChatWall-io/chatwall) | [Privacy Guardrail](https://github.com/dfki-dsa/pii-guardrail-browser-extension/) | [PasteGuard](https://github.com/sgasser/pasteguard) | [mask2ai](https://mask2ai.com/) |
|---|---|---|---|---|---|---|
| Arabic text | yes | not mentioned | not among its 7 languages | "multilingual" model, languages not listed | "multilingual", languages not listed | English and Turkish formats |
| Maghreb, Egypt, Levant and Gulf IDs and phones | yes | not mentioned | not mentioned | not mentioned | not mentioned | not mentioned |
| Sites | 15 | 13, and any you add | 4 named | 3 | 3, experimental | 2 |
| Hides on send, not only on paste | yes | yes | yes | paste only | not stated | yes |
| Names without a word list | no | no | no | optional model, about 1 GB of memory | model, in a local proxy | no |
| IP addresses, domains, crypto wallets | no | yes | not stated | IP addresses | IP addresses | no |
| Files | text, Excel, Word and PDF: checked, masked copy offered | not inspected | not stated | not stated | not stated | text and Office files on claude.ai |
| Licence | AGPL-3.0 | Apache-2.0 | source visible, not open source | Apache-2.0 | Apache-2.0 | MIT |

Pick another one if you need names caught by a language model (Privacy Guardrail, PasteGuard), server logs with IP addresses
and domains masked, or your own list of sites (Prompt Privacy Shield).

## For developers

```bash
python extension-tools/py2js.py          # after any change to the detector's rules
python extension-tools/build.py          # after any change to the site list; --pack writes dist/*.zip, one of them the source Mozilla asks for
node --test extension-tools/unit/*.test.mjs
cd extension-tools && npm ci --ignore-scripts && npm run files   # Excel, Word and PDF, without a browser
npm run keyboard                         # a phone keyboard that misbehaves, without a browser
npx playwright install chromium && npm run e2e
```

Licence: the extension as a whole is AGPL-3.0, because it contains the detector; the code around the detector may be reused under
MIT ([details](../extension/LICENSE.md)).
