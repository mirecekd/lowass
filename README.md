<img src="https://capsule-render.vercel.app/api?type=waving&height=200&color=0:202323,55:303635,100:e7ac80&text=LOWASS&fontColor=f1d6b4&fontSize=58&fontAlignY=38&desc=LOcal%20Windows%20ASSistant%20%C2%B7%20live%20call%20helper&descSize=20&descColor=f1d6b4&descAlignY=60" width="100%" alt="" />

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.13-e7ac80?style=for-the-badge&logo=python&logoColor=e7ac80&labelColor=303635)](https://www.python.org/)
[![Amazon Transcribe](https://img.shields.io/badge/Amazon-Transcribe-e7ac80?style=for-the-badge&logo=amazon-aws&logoColor=e7ac80&labelColor=303635)](https://aws.amazon.com/transcribe/)
[![Strands Agents](https://img.shields.io/badge/Strands-Agents-e7ac80?style=for-the-badge&labelColor=303635)](https://strandsagents.com/)
[![License MIT](https://img.shields.io/badge/License-MIT-e7ac80?style=for-the-badge&labelColor=303635)](LICENSE)
[![Tests](https://img.shields.io/github/actions/workflow/status/mirecekd/lowass/tests.yml?branch=main&style=for-the-badge&label=TESTS&color=e7ac80&labelColor=303635)](https://github.com/mirecekd/lowass/actions)

[![Buy Me a Beer](https://img.shields.io/badge/If%20you%20like%20my%20work%20you%20can-Buy%20Me%20a%20Beer-e7ac80?style=for-the-badge&labelColor=303635)](https://buymeacoffee.com/mirecekd)

</div>

## 🚀 What is LOWASS?

A floating always-on-top window for Windows that listens to your work conversation (microphone + system audio), transcribes it live and quietly works for you in the background: it fact-checks claims, looks things up through your mcphub, offers a suggested answer when someone asks you something, and keeps a running facts sheet of the meeting. It has a chat box and a small live-caption panel, but no transcript view.

## 🧠 How it works?

### 1. Listen
- Your microphone is "Ja", the system audio of the call (loopback) is "Protistrana".
- Amazon Transcribe streams the words while you speak (Groq Whisper is kept as a fallback). Foreign speech can be translated on demand.

### 2. Think
- A Strands agent reads the recent conversation and a rolling facts sheet, and uses your mcphub tools (Jira, Confluence, GitLab, GitHub, web, AWS docs). It is read-only: write-like tools are blocked.

### 3. Tell you quietly
- Findings appear in the window with verdict colours. A small card suggests what to answer when a question was put to you and you stay silent. Nothing steals the keyboard focus.

## ✨ Features

- Live captions, wake phrase, Private mode, Screen button, shortcut buttons (summary, actions, decisions, now).
- Suggested-answer card, rolling facts sheet, meeting memory with a summary at the end and search over past meetings.
- Czech, Slovak, English and German speech by default (in this order), more by configuration.

## 🛠️ Technology Stack

Python 3.13, tkinter, Strands Agents (via a LiteLLM proxy), Amazon Transcribe and Translate, SQLite with Cohere Embed v4 vectors, mcphub. Windows at runtime, tests run on Linux.

## ⚙️ Setup (Windows)

Short version below; the step-by-step guide with checks and troubleshooting is in `QUICKSTART.md`.

1. Install Python 3.13 (from python.org or the Microsoft Store; tkinter is included). The `py` launcher is NOT required: `run.bat` finds `py`, `python` or `python3` by itself.
2. Define your SSO profile in `%USERPROFILE%\.aws\config` (the profile named in `lowass.toml [transcribe].profile`, default `anycompany-ai`). The AWS CLI is not needed: the app signs in itself with a device code (a browser page opens, you type the password and MFA there). `/login` in the chat box or `run.bat --login` repeats it.
3. Copy `.env.example` to `.env` and fill in the keys. `lowass.toml` is created from `lowass.toml.sample` on the first start; then set your AWS profile, mcphub addresses and projects in it.
4. Run `run.bat` (first start creates `.venv` and installs requirements).

`run-silent.bat` starts it without a console window. `python -m lowass --no-audio` starts only the window and chat.

Desktop icon: `.venv\Scripts\python scripts\make_shortcut.py` puts a `LOWASS` shortcut with the icon (`assets/lowass.ico`) on the desktop; it starts the app without a console window (everything goes to `lowass.log`). Run `run.bat` once first, it creates `.venv`. `scripts/make_icon.py` draws the icon again.

## 🧭 Use

- Fact-check checkbox (auto mode): after a pause in the conversation the assistant reviews what was said and posts findings only when it has something (CONFIRMED / FALSE / UNVERIFIED / INFO, in Czech POTVRZENO / NEPRAVDA / NEOVERENO / INFO).
- `Ctrl+Alt+Space` or the Fact-check button: review the recent conversation now.
- Windows and monitors: the main window starts on the monitor with the HIGHEST number (`[ui].monitor = "last"`; `"primary"` or a number such as `2` work too) and is as HIGH as the monitor (`[ui].height = "full"`: from the top edge to the taskbar; a number of pixels works too and then `y` is the distance from the top). With a single monitor everything is simply on it, and a number that does not exist falls back to the highest one. The hint card, the transcript window, the facts window and the tooltips always stay on the monitor the main window is on. The transcript window (top) and the facts window (bottom) are stacked right next to the main window on its left, the transcript 60% and the facts window 40% of the monitor's height; the hint card is short-lived, so it simply lies over them while it is shown. Drag the main window to another monitor and the next card or window opens there.
- Transcript window: the main window is chat only; the live transcript lives in a second small window in the TOP slot (half of the monitor's height, right next to the main window; the facts window is below it). It opens at the start (`[ui].transcript_open = true`) and with the `Transcript` toolbar button (blue = open); the X hides it and turns the button off, it never changes the translation. It never takes the keyboard focus and can be dragged. It shows the whole running transcript of both sides (grey = still changing, white = final, the microphone and the loopback are labelled separately), scrolls, and puts the translation of a foreign sentence under it in blue (`-> ...`). The translation is no longer written into the chat log.
- Translation: foreign speech is only transcribed, unless the `Translate` checkbox at the top of the transcript window is ticked: then every foreign sentence (German by default; the languages you understand are in `[translate].understood`) is translated into Czech about 0.1 s after it is final and shown under the sentence in blue. Off = Amazon Translate is never called. `[translate].on_start` sets the state at start (default off).
- Buttons under the log (`[[ui.shortcuts]]` in `lowass.toml`): `Fact-check` (same as `Ctrl+Alt+Space`), `Summary`, `Actions`, `Decisions`, `Now`. Each custom button runs its own prompt over the WHOLE meeting so far. Add, rename or remove buttons in the config.
- Day and night colours: the `Day` / `Night` button on the second toolbar row switches ALL windows at once (chat, transcript, facts, hint card, project picker, tooltips) between the dark look and a light Copper look (paper background, dark text, copper accent). At the start the mode follows the Windows setting (apps light or dark); `[ui].theme = "day" | "night" | "auto"` sets it in the config, and a choice made with the button is remembered and wins at the next start.
- Wake phrase: say `Tose Samo`, `Samo Seto` or `Samo Tose` (microphone only) at the START of a sentence, also after a lead-in word (`hele Tose Samo, ...`; the words are `[wake].lead_ins`: hey, hej, hele, ty, kamo, at most two in a row), or at the END of it (`What now, Tose Samo?`), and the rest of the sentence goes to the assistant as a question, like typing it. A name in the MIDDLE of a sentence is only a mention and does nothing. A phrase that is also an ordinary word can be limited to the start with `[wake].start_only` (so `on Friday` does not wake it). A bare phrase waits for your next sentence. The phrases are in `[wake]`. A question asked while an automatic check is still running WAITS its turn (`[agent].queue_wait_sec`, 60 s) instead of being rejected; the status line says `waiting for the previous request...`. Only automatic checks and hints skip when the agent is busy.
- Private (toolbar button or `Ctrl+Alt+P`): red while on. It FREEZES the current state: nothing new is listened to, translated or stored and the assistant makes no automatic comments, but what was already running finishes and stays on screen (the sentence being said, its translation, a request that is with the model). For `[private].drain_sec` (10 s) the recognised text of that sentence is still accepted, then everything is muted. A question you type or a button you press still works (your own act). With `[private].start_on = true` LOWASS starts paused (Private on, red) and the same button is the Play button: nothing is listened to, transcribed, sent or stored until you press it or `Ctrl+Alt+P`, and the AWS sign-in also waits until then.
- Call detection (`[call]`, Windows): LOWASS watches whether Teams holds the microphone (the Windows microphone consent store, key `[call].app`, default `MSTeams_8wekyb3d8bbwe` = the new Teams). With `[call].enabled = true` (default) it starts PAUSED in Private, which now means "waiting for a call" (the status line says so; no project question at the start). When a call starts (the microphone is held for `start_sec`, 2 s) and a NEW empty meeting waits in Private, the window comes to the front and offers the project list (with a single project it just starts listening); the pick leaves Private, and closing the dialog keeps Private on. If you are already listening, or paused in the middle of a meeting, nothing happens. When the call ends (the microphone is free for `end_sec`, 8 s) and you were listening, a question offers to close the meeting and write the summary. `Close meeting` leaves Private on with a new empty meeting, so the next call starts the same way. Press `Private` any time to listen without a call. `[call].enabled = false` turns it all off. Start LOWASS with Windows: `python scripts/make_shortcut.py --startup`.
- Hover a shortcut button: a yellow tooltip shows its whole prompt (or the short `hint = "..."` of that button in the config).
- Screen button / `Ctrl+Alt+S`: screenshot of the PRIMARY monitor (your Teams window). The assistant window hides for the moment of the grab, the picture is saved into the meeting folder and sent to the agent, which reads it and checks what it can.
- Suggested answer (`[hint]`): when the other side asks YOU something (a question, your name in any Czech form such as Miroslave / Mirku, or an opener like "could you") and you do not answer for `wait_sec` (12 s), the assistant looks at the conversation and the facts sheet and may show a small card to the LEFT of the window with one or two sentences to say. The card never takes keyboard focus, goes away by itself after `card_sec` or when you answer, and a click on it or `Ctrl+Alt+C` copies the text. The assistant may also decide there is nothing worth suggesting; then nothing shows. Silent in Private. Off with `[hint].enabled = false`.
- Facts sheet (`[facts]`): a short running sheet of numbers, dates, people, what was agreed and what is open. It is updated from the NEW part of the transcript only (every `min_new_words` words), saved as `facts.md` in the meeting folder and given to the assistant with every request. It needs `LITELLM_*` in `.env`; without them hints still work but there is no sheet.
- Facts window: when the model decides there are facts, a small window opens BY ITSELF in the BOTTOM slot (under the transcript window, the other half of the monitor's height, the same size) and the sheet is kept up to date in it, with the headings (NUMBERS, DATES, PEOPLE, AGREED, OPEN) in copper. It opens only once per meeting, so closing it with the X is respected; the `Facts` button in the toolbar opens and closes it any time. Clear and a project switch start a new meeting with an empty sheet.
- Toolbar: row one is `Close meeting`, `Screen`, `fact-check`, the model and the language dropdown; row two is `Private`, `Transcript`, `Facts` and the project dropdown. The model and project boxes grow with the window. The language and the project always start on `default`; only the model choice is remembered between starts.
- Recognition language (the dropdown next to the model): `default` keeps the order of `[transcribe].languages` (cs, sk, en, de). Pick a language and it moves to the FRONT of the list for the NEXT sentence. This matters because the order is a prior for SHORT sentences (measured on the real service): with Czech first, short German sentences were taken for Czech (0 of 6 right, garbled text); with German first, 6 of 6 were right. Long sentences are recognised correctly in any order. The price is the same in the other direction: with German forced first a short Czech sentence is taken for German, so switch back to `default` when the talk turns Czech.
- Translation FROM / TO (two dropdowns at the top of the transcript window): `default` = `[translate].from_default` into `[translate].to_default` (de-DE into cs-CZ, so only German is translated). Choose `en-US` to `cs-CZ` and English is translated and German is not. FROM also offers `any` (every language you do not understand, the old behaviour). A sentence is never translated into its own language. A sentence is translated only when the recognition LABELLED it with the FROM language, so for a short German sentence pick German in the recognition dropdown as well.
- Memory: every meeting is stored in `data/<project>/<session>/` (`transcript.md`, `chat.md`, `summary.md`, `screens/`) and embedded with Cohere Embed v4 into the local SQLite store `data/memory.db`. A meeting ends on Close meeting, on a project switch and on exit. When it ends a summary is written, shown in the window and stored. A long meeting is no longer lost when the model hits its output cap (`[agent].max_tokens`, 64000): a cut-off summary is kept and marked. The agent can search the older meetings itself (tool `search_past_meetings`, current project only unless you say all).
- agentmemory: keep a copy of meetings in the user's agentmemory server and search it (optional, `[agentmemory]`, `QUICKSTART.md` section 9). Nothing is sent in Private mode; projects `private` and `testing` are never sent. The facts sheet is sent once, when the meeting ends.
- Look at an older meeting (`/load`): type `/load` in the chat box to list the stored meetings of the current project (`/load all` = every project), `/load 3` or `/load <id or its start>` opens one, `/unload` leaves. It is READ-ONLY: nothing is written (not a byte in `data/`), nothing is sent to agentmemory, the running meeting, the facts sheet and the assistant's memory stay as they were. While a meeting is loaded the shortcut buttons (`Summary`, `Actions`, ...) and the questions you type work over THAT meeting's transcript, chat and last facts sheet, so a summary that failed at the time can be made now. Fact-check works only on the running meeting.
- Clear chat button (bottom right, next to the shortcut buttons): wipes only the chat window, for example the summary left there after `Close meeting`. It does not touch the assistant's context, the memory or the meeting.
- Close meeting button (it replaced Clear): the meeting is over. LOWASS switches to Private first (listening stops, red button), lets the last sentence and the running request finish, then writes the summary, stores the meeting and sends it to agentmemory, wipes the window and the assistant's context and starts a new, empty meeting. The status line says `Meeting closed: summary and memory done` when everything is finished (or that agentmemory was not reachable and the events wait). It stays in Private: press `Private` (or `Ctrl+Alt+P`) when the next call starts.
- `Ctrl+Alt+L`: raise the window and focus the chat box.
- Language: it answers in the language of the conversation (English or Czech); any other language is translated into English.
- Model: pick it in the dropdown (list in `lowass.toml [models]`, default `global.anthropic.claude-haiku-5-5`; the list is yours to edit). The choice is remembered.
- Project: one dropdown in the second toolbar row (customer A, customer B, ...). It switches the mcphub address and the project prompt (both in `lowass.toml [projects.<key>]`) and starts with a clean context. The app ALWAYS starts on `[projects].default`; a project you pick lasts until the app is closed (nothing is saved).
- Colours: answer lines starting with FALSE / NEPRAVDA are red, CONFIRMED / POTVRZENO are green, INFO is violet (looked up and sure), and the assistant's own opinion (a bullet starting with OPINION / NAZOR) is YELLOW, so a judgement is never mistaken for a verified fact. Blue is only for translations. The groups are `verdict_red`, `verdict_green`, `verdict_info`, `verdict_opinion` in `lowass.toml [ui]`; the system prompt tells the model to mark its opinion.
- Languages (speech): Czech, Slovak, English and German by default (in this order), more in `lowass.toml [transcribe].languages`. A language that is NOT in this list is not recognised: Transcribe then picks the closest listed one and writes nonsense (verified with Spanish: "Buenos diasodos la la visamos", labelled English, and no translation). Add its code (for example `"es-ES"`) and it is recognised and, with the Translate button on, translated into Czech. Nothing else has to be switched on. One dialect per language. Do not add many: in a test with six languages a short Spanish sentence was labelled Czech again, with five it was right, so list only the languages that really occur.
- Type a question in the box: it sees the recent conversation as context.

## 🔧 Configuration

- `.env`: secrets (LiteLLM, mcphub token, optional Groq key). AWS access is a profile name in `lowass.toml`, never keys or role ARNs.
- `lowass.toml`: thresholds, timings, hotkeys, window, prompts, read-only guard, `[memory]` (data folder, chunking, summary on/off), `[embeddings]` (model, dimensions). It is YOUR local file and is not in git: the first start creates it by copying `lowass.toml.sample`, which is the template that is in git. Edit `lowass.toml` (projects, mcphub addresses, AWS profile, your names for the hint card); when a new version brings a new section, compare with the sample.
- Which project is starting? With 2 or more projects a window with one big button per project opens at the start of every NEW meeting: when the app starts, and when you press Play (button, `Ctrl+Alt+P`) after `Close meeting`. Nothing is heard until you press a project button: it switches to that project (the current one just continues) and starts listening. Closing the window (Esc or the X) keeps Private on. Pausing and resuming in the middle of a meeting does not ask. `[ui].ask_project = false` turns it off.
- `[private]`: `drain_sec` (how long the sentence being said is still accepted after Private is switched on) and `start_on` (`true` = start paused, Private on, until you press Play).

The assistant is read-only: tools whose names look like writes are blocked.

### Speaker names (experimental)

With `[speaker] enabled = true` in `lowass.toml`, a finished sentence of the OTHER side (`other_label`) is shown and stored as `Name: sentence`, where Name is the Teams participant whose tile border was lit while the sentence was said. If two borders lit up during one sentence, the one lit longest wins; if none was lit, the sentence keeps the plain `other_label`. Your own sentences always keep `my_label`, and live partial lines never get a name. The translation is made from the sentence without the name.

- Needs: Teams new client in gallery view, its window visible and not minimised, and `pywinauto`, `mss` and `numpy` installed. Teams is found automatically.
- Keep the LOWASS window away from the Teams tiles: it sits at the right edge of the last monitor and can cover them, then the detector reads LOWASS pixels instead.
- Cannot do: tell apart people who share one tile (a meeting room), name speakers when the tiles are not shown (other layouts, minimised window), or place a name exactly when people talk over each other. The start of a sentence is estimated from its length, so the name can be wrong around speaker changes.
- Tuning (`lead_seconds`, `min_overlap`, `fps`) is in `lowass.toml.sample`. If anything fails at start, LOWASS runs as before, without names.

## Move a meeting to another project

Close the meeting in LOWASS first (Close meeting) and exit the app, then run:

```text
python -m lowass.move_meeting
```

It lists the last 30 meetings, asks which one and which target project, prints exactly what it will change and asks
`Apply? [y/N]`. Nothing is written before you answer `y`. It moves the folder `data/<project>/<id>`, updates `memory.db`
(one transaction, rolled back when the rename fails) and re-sends the meeting to agentmemory under the new project.

- `--dry-run` prints the plan and exits; `--yes` skips the question; `--sid ID` and `--to KEY` skip the menus; `--limit N`;
  `--config NAME`.
- agentmemory: the new summary, facts and transcript lines are sent first. The old summary/facts memories are searched by
  their concept `lowass-meeting-<id>` and listed; the REST delete call is not verified, so delete them by hand
  (MCP tool `memory_governance_delete`). The old transcript observations CANNOT be deleted through the API: they stay under
  the old project `lowass-<name>`.
- A project in `[agentmemory].exclude` is never sent: moving to it is local only (old memories are not removed); moving
  from it to a normal project is a new upload.
- If agentmemory fails the local move stays done and the tool says `agentmemory part INCOMPLETE`. Redo only that part with
  `python -m lowass.move_meeting --resend --sid ID --to KEY` (KEY = the project the meeting is in now). Identical
  observations are meant to be de-duplicated by the server (unverified).

## 🐞 Debug

Debug is on by default while testing (`lowass.toml [debug]`): stats rows at the bottom of the transcript window (mic level vs. threshold, segments, Whisper results, agent calls), grey `~` lines there with what Whisper heard, warnings for a dead microphone, and `lowass.log` next to the config (all audio devices, per-segment STT timing, thread crashes). `python -m lowass --debug` forces it on. Set `save_wav_dir = "debug-wav"` to save the audio sent to Whisper. Turn it off with `enabled = false` when everything works.

## 🧪 Development

`pip install -r requirements-dev.txt`, then `pytest`. Live check without audio: `python scripts/smoke_live.py "question"`.

Version format `YYYYMMDD.X` (build day and the counter of that day). Every push to `main` runs the tests; when they pass, CI writes the next free version into `lowass/__init__.py` (commit `chore: release <v>`), tags it and creates a GitHub Release. Run `git pull` to get the new version into the window title; `python scripts/release.py` prints the next free one.

## ☕ Support

<div align="center">

[!["Buy Me A Coffee"](https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png)](https://www.buymeacoffee.com/mirecekd) [!["PayPal.me"](https://www.paypalobjects.com/en_US/i/btn/btn_donateCC_LG.gif)](https://www.paypal.com/donate/?business=LJ5ZF7Q9KMTRW&no_recurring=0&currency_code=USD)

</div>

## 📄 License

MIT License - see the `LICENSE` file for details.

## 👤 Author

Miroslav Dvorak - mirecekd@gmail.com

<img src="https://capsule-render.vercel.app/api?type=waving&height=110&section=footer&color=0:e7ac80,55:303635,100:202323" width="100%" alt="" />
