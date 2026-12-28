# Time

<p align="center">
  <img src="img/icon.png" alt="Time application icon" width="128" />
</p>

<p align="center"><em>Schedule your power. Reclaim your time.</em></p>

**Time** is a lightweight Windows system-tray utility that schedules an automatic
**sleep** or **shutdown** — either at a specific time of day or after a countdown.

It is free, open-source software (MIT license) for Windows 10 and 11 (64-bit),
written in Python with a PySide6 user interface. It needs no administrator
rights and works entirely offline.

## At a glance

- **Two scheduling modes** — pick an exact time of day, or a countdown (hours/minutes/seconds).
- **Two actions** — put the PC to sleep, or shut it down.
- **Tray-first design** — runs quietly in the notification area; no taskbar clutter.
- **Warning notifications** — reminders before the action fires, so you are never surprised.
- **Always cancellable** — stop a scheduled action at any time before it runs.
- **No admin rights, no data collection** — fully offline; nothing ever leaves your machine.
- **Light/Dark/System themes**, 12- or 24-hour clock.
- **Open source** — MIT licensed; the repository is named *TimeTray*.

!!! note "Releases are built manually"
    `Time.exe` is not committed to the repository. Running the
    **Build Windows Executable** workflow from the repository's Actions page
    builds it **and publishes it as a GitHub Release tagged with the app
    version** (e.g. `v0.1.0`). See [Installation](installation.md) for the
    step-by-step.

## Where to go next

1. **[Install Time](installation.md)** — get `Time.exe` from the build workflow, build it yourself, or run from source.
2. **[Getting started](getting-started.md)** — schedule your first sleep or shutdown in under a minute.
3. **[Scheduling guide](scheduling-guide.md)** — everything about both modes, warnings, cancellation, and edge cases.
4. **[Settings](settings.md)** — defaults, themes, notifications, and where settings live on disk.
5. **[Privacy](privacy.md)** — what Time does (and does not) do with your data. Short version: nothing leaves your machine.

!!! tip "One schedule at a time"
    Time keeps exactly **one active schedule**. Starting a new one asks whether
    you want to replace the current one, so you can never end up with two
    competing timers.
