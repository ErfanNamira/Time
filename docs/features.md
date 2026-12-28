# Features

Time is deliberately small: it does one thing — schedule a sleep or shutdown —
and stays out of your way while doing it. This page is the complete feature
reference; nothing is listed here that the app does not actually do.

## Tray-first design

- Runs entirely from the **system tray** (the notification area next to the clock).
- **Left-click or double-click** the tray icon to open the main window.
- **Right-click** for a context menu (schedule, cancel, settings, quit).
- Closing the window **minimizes to the tray** — the app keeps running and your schedule stays live. This is configurable in [Settings](settings.md).
- The tray icon reflects the current state: **idle**, **scheduled**, **warning** (near execution), or **error**.

## Single instance

Only one copy of Time runs at a time. Launching it again simply brings up the
window of the already-running instance — no duplicate tray icons, no competing
schedules.

## Scheduling modes

Exactly **one schedule** is active at a time.

| Mode | Input | Example |
|---|---|---|
| **At a specific time** | Hours and minutes on a 24-hour clock | 23:30 tonight |
| **Countdown** | Hours / minutes / seconds | 2 hours 5 minutes |

- **Specific time** — if the chosen time has already passed today, it is automatically scheduled for tomorrow. The app shows the exact scheduled date/time and the time remaining.
- **Countdown** — uses a monotonic clock, so changing the system clock does not make the countdown drift. The app shows total duration, the target execution time, and the time remaining.

See the [Scheduling guide](scheduling-guide.md) for details.

## Actions

### Sleep

Puts Windows to sleep (the S3 sleep state) using the native
`SetSuspendState` API. This is sleep — **not** hibernation and not a hybrid
of the two.

### Shutdown

Performs a **normal, non-forced shutdown** through the native
`InitiateSystemShutdownEx` API:

- Windows shows its own short countdown dialog (about 15 seconds).
- Open applications get the chance to close cleanly and save their work — Time never force-kills anything.
- The shutdown can be cancelled **through Time** (which calls `AbortSystemShutdown`) up to the moment Windows executes it.
- Time only ever cancels shutdowns that it initiated itself; it never touches shutdowns started by other programs, the Start menu, or an administrator.

!!! note "The 15-second dialog is by design"
    Because Time uses a non-forced shutdown, the native Windows countdown
    dialog is expected behavior — it gives every application (and you) a final
    chance to back out safely.

## Confirmation and cancellation

- A **confirmation dialog** is shown before any schedule is started, summarizing what will happen and when.
- If a schedule is already active when you start a new one, Time asks whether to **replace** it.
- A schedule can be **cancelled at any time before execution** — from the tray menu ("Cancel Scheduled Action"), from the main window, or during the warning period.

## Warning notifications

Time sends **native Windows notifications** through its tray icon for
scheduled confirmations, upcoming warnings, cancellations, and failures.

Before the action executes, you get warning notifications at configurable
intervals — by default **5 minutes**, **1 minute**, and **10 seconds** before
execution. Warnings can be turned off or retimed in [Settings](settings.md).

## Restart recovery

- If Time is closed (or restarts) while a schedule is pending, it **offers to restore** the schedule on the next launch.
- A schedule whose time passed while the computer was off or asleep is reported as **missed** — it is never silently executed after a reboot. Within a short grace window, a schedule that just came due is still executed.

!!! warning "Computers can't run code while asleep"
    Time cannot fire while the machine is asleep. If a scheduled time passes
    during sleep, it is reported as missed when the computer wakes (see
    [Scheduling guide](scheduling-guide.md#sleep-hibernate-and-missed-schedules)).

## Start with Windows

Optional and **off by default**. When enabled, Time registers itself under the
current user's registry Run key (`HKCU\...\Run`) — no administrator rights and
no system services involved. Turn it off any time in [Settings](settings.md) or
via Windows' own startup-apps settings.

## Appearance

- **Light / Dark / System** theme for the main window.
- **12- or 24-hour clock** display.
- Time remembers your last scheduling mode and last action, so the app is ready the way you left it.

## Settings storage

Settings are stored as a plain JSON file in your user profile
(`%APPDATA%\Time\settings.json`) — never in the install directory. If the file
is missing, corrupt, or contains invalid values, Time safely falls back to
defaults instead of failing.

## Privacy

Fully offline. No telemetry, no analytics, no accounts, no advertising, no
network access of any kind. See [Privacy](privacy.md).
