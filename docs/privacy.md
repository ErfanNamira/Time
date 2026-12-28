# Privacy

Time is a local tool, and its privacy posture is simple: **nothing leaves your
machine.**

## Explicit statements

- **Fully offline.** Time makes no network requests of any kind. There is no
  code in it to talk to a server.
- **No telemetry and no analytics.** No usage statistics, no event tracking,
  no crash reporting, no fingerprints.
- **No accounts.** No sign-up, no login, no license keys, no activation.
- **No ads and no trackers.** Nothing is bundled with the app.
- **No auto-update checks.** The app does not phone home to look for new
  versions.

## What is stored on your computer

| File | Purpose |
|---|---|
| `%APPDATA%\Time\settings.json` | Your preferences (theme, notification timing, autostart, and so on). Plain, human-readable JSON. |
| A small schedule-state file | The pending schedule, used to offer restore after a restart. |

That's the complete list. Settings are stored in your user profile — **never**
in the install directory.

## What this means in practice

- You can use Time on an air-gapped machine.
- Firewalls will never see connection attempts from `Time.exe` (other than
  anything Windows itself does).
- Deleting the two files above removes every trace of the app's data.

!!! note "Verify it yourself"

    Time is open source (MIT). You can read every line of code, and build the
    executable yourself with PyInstaller — see
    [Installation](installation.md) and [Contributing](contributing.md).
