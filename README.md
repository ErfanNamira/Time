# Time

<div align="center">

<img src="assets/icon.png" alt="Time application icon" width="96" />

**Schedule your power. Reclaim your time.**

[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-blue)](#system-requirements)
[![Python](https://img.shields.io/badge/python-3.12%2B-3776AB)](#manual-build)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow)](LICENSE)

*A lightweight Windows system-tray utility that schedules automatic **sleep** or
**shutdown** — at a specific time of day, or after a countdown.*

</div>

---

**Time** lives quietly in your system tray and does one job well: turning your
computer off when you tell it to. At 22:30. In 30 minutes. After the download
finishes. Pick a time, pick an action, forget about it — and cancel it any time
before it runs.

It is a native-feeling tray tool, not a big application: single-file
executable, no console window, no installer, no administrator rights, no
network access, no telemetry.

## Features

- **Tray-first design** — starts in the notification area; left-click to open
  the compact scheduling window, right-click for quick actions (schedule
  sleep/shutdown in 15 min, 30 min, 1 h, 2 h, or custom).
- **Two scheduling modes**
  - *At a specific time* — 24-hour clock input; a time that already passed
    today is automatically scheduled for tomorrow (at 23:00, picking 07:00
    schedules tomorrow 07:00).
  - *Countdown* — hours/minutes/seconds with quick presets; anchored to the
    monotonic clock so system clock changes never drift it.
- **Two power actions**
  - *Sleep* — native Windows sleep (`SetSuspendState`; not hibernation).
  - *Shutdown* — normal, non-forced shutdown via
    `InitiateSystemShutdownEx`: applications close normally and a short
    native Windows countdown gives you a final cancellation window.
- **Warnings before execution** — desktop notifications at 5 min, 1 min and
  10 s (configurable), each one a last chance to cancel.
- **Reliable cancellation** — from the window, the tray menu, or the warning
  period. Time only ever cancels shutdowns it initiated itself.
- **Restart recovery** — if Time closes with a pending schedule it offers to
  restore it on the next start; a schedule whose time passed while the
  computer was off is reported as *missed* and never silently executed.
- **Single instance** — launching Time again just brings up the running one.
- **Start with Windows** (optional, off by default, per-user registry Run
  key — no admin rights).
- **Polished settings** — light/dark/system theme, 12-/24-hour clock,
  notification preferences, configurable warning intervals, remembered
  mode/action. Stored in `%APPDATA%\Time\settings.json` with safe recovery
  from corruption.
- **Tray icon states** — idle / scheduled / warning / error at a glance.

## Screenshots

The application icon:

<div align="center">
<img src="assets/icon.png" width="64" alt="Time icon" />
</div>

Window and tray screenshots will be added with the first tagged release.

## Installation

### Get the executable (manual CI build → tagged release)

The Windows executable is built by a **manually triggered** GitHub Actions
workflow, which also publishes it as a **GitHub Release tagged with the app
version** (currently `v0.1.0`). To produce the release:

1. Open the repository on GitHub and go to **Actions**.
2. Select **Build Windows Executable** in the workflow list.
3. Click **Run workflow** → **Run workflow** (branch: `main`).
4. When the run finishes, the executable is available two ways:
   - **Releases** (`v0.1.0` → `Time.exe`) — no GitHub login required to
     download; or
   - the run's artifact **`Time-Windows-x64`** (login required).
5. Extract `Time.exe` anywhere and run it — it starts directly in the
   system tray. No installation, no admin rights.

### Run from source

Requires Python 3.12+ on Windows:

```bash
pip install -r requirements.txt
python src/time_app/main.py
```

## Usage

1. **Start Time** — it appears in the system tray (you may need the "^"
   hidden-icons popup). Left-click (or double-click) the icon to open the
   window.
2. **Choose a mode** — *At a specific time* or *Countdown* — and an
   **action**: Sleep or Shutdown.
3. **Start Schedule** — confirm the dialog. A notification confirms the
   schedule; the tray icon turns blue and its tooltip shows the countdown.
4. **Cancel any time** — *Cancel Schedule* in the window, or right-click the
   tray icon → *Cancel Scheduled Action*. Right-click also offers
   *Show Remaining Time*, quick presets, and *Exit*.
5. Closing the window minimizes to the tray (configurable in *Settings*).

> [!NOTE]
> A sleeping computer cannot run any software. If the scheduled moment passes
> while Windows is asleep or powered off, Time reports the schedule as
> *missed* when the machine wakes (it still executes if it is only seconds
> late). Time does not configure wake timers — that is a deliberate,
> documented limitation.

## Manual build

Requires Python 3.12+ on Windows:

```bash
pip install -r requirements.txt -r requirements-dev.txt
pyinstaller Time.spec --noconfirm
```

The result is a single, console-free `dist\Time.exe` with the application icon
embedded. The same steps run in CI (see below), so a local build and the
workflow build are identical.

To regenerate the icon assets: `python tools/make_icons.py` (dev dependency
Pillow only — the shipped app draws tray icons with Qt at runtime).

## GitHub Actions

This repository has two workflows, both **manual only** (`workflow_dispatch`)
by design — nothing runs automatically on push, PR, schedule, or release:

- **`build.yml` — Build Windows Executable**: runs the full test suite on a
  Windows runner (power operations mocked; CI never suspends or shuts down
  the runner), builds with PyInstaller, verifies `Time.exe` exists, uploads
  it as the artifact `Time-Windows-x64`, and publishes it as a **GitHub
  Release tagged with the app version** (e.g. `v0.1.0`) — re-running the
  workflow for the same version refreshes that release's assets instead of
  duplicating it. The version is read from
  [`src/time_app/__init__.py`](src/time_app/__init__.py).
- **`deploy-docs.yml` — Deploy Documentation**: builds the MkDocs Material
  site and publishes it to GitHub Pages. Before the first run, enable Pages
  in the repository settings (**Settings → Pages → Source: GitHub Actions**).
  To preview locally: `mkdocs serve`.

## Documentation

The full documentation lives in [`docs/`](docs/index.md) (MkDocs Material,
10 pages: features, installation, getting started, scheduling guide,
settings, FAQ, troubleshooting, privacy, contributing) and is served on
GitHub Pages once the deploy workflow has run — see
[GitHub Actions](#github-actions) above.

## System requirements

| | |
|---|---|
| OS | Windows 10 or Windows 11, 64-bit |
| Rights | Standard user account (no administrator rights) |
| Runtime | None — `Time.exe` is a self-contained PyInstaller onefile |
| Permissions | None beyond a normal desktop session; shutdown/sleep use per-user privileges granted by default |

## Privacy

Time works **completely offline**. It contains no telemetry, no analytics, no
advertising, no accounts, and makes **no network requests at all**. The only
data it stores is its own configuration (a few hundred bytes of JSON under
`%APPDATA%\Time\`). See [docs/privacy.md](docs/privacy.md).

## Performance

Built to be invisible while it waits. Measured on the packaged build
(PyInstaller onefile, PySide6, offscreen platform for headless sampling):

- **Idle CPU: 0.00%** — zero scheduler ticks consumed in a 10-second sample
  while sitting in the tray with no schedule.
- **Active CPU: 0.00%** — also zero during a 10-second sample with an 8-hour
  schedule armed.
- **Single-threaded** — the whole application is one Qt event loop; there are
  no background threads at all.
- **Memory** — ~60–66 MB RSS including the bundled Qt libraries (the private
  working set on Windows is lower).

How it stays quiet:

- **Event-driven scheduling** — a single re-armed `QTimer` computes the exact
  delay to the next interesting moment (execution or the next warning). An
  active schedule wakes the process at most once per minute; an idle one,
  never. No polling loops.
- **Monotonic countdowns** — durations never accumulate drift, and wall-clock
  schedules follow clock/timezone/DST changes by re-evaluating on each tick.
- **No disk churn** — settings and the tiny schedule-state file are written
  only on user action; preference writes are debounced.
- **Cached icons** — tray icons are rendered once per state, never
  regenerated on a timer.

## License

[MIT](LICENSE) © 2026 TimeTray contributors.

## Contributing

Issues and pull requests are welcome. Development setup:

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest                   # runs headless (offscreen Qt, mocked power ops)
mkdocs serve             # documentation preview
```

Please keep both GitHub Actions workflows manually triggered — no push/PR
triggers. See [docs/contributing.md](docs/contributing.md) for conventions,
test policy (power operations must stay mocked in CI) and the build process.
