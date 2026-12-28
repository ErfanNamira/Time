# Scheduling guide

This page covers Time's scheduling in depth: how each mode computes its
deadline, what happens at execution time, and the edge cases (system clock
changes, restarts, and sleep) that matter in practice.

## One schedule at a time

Time keeps **exactly one active schedule**. Starting a new schedule while one
is active prompts you to **replace** it. This is by design: two overlapping
sleep/shutdown timers are almost never what anyone wants.

## Choosing an action

| Action | What happens | Notes |
|---|---|---|
| **Sleep** | Windows enters sleep (S3) via the native `SetSuspendState` API | This is sleep — not hibernation |
| **Shutdown** | Normal, non-forced shutdown via `InitiateSystemShutdownEx` | Windows shows a short native countdown dialog (about 15 seconds); open applications can close and save; cancellable through Time via `AbortSystemShutdown` |

For a shutdown:

- Nothing is force-killed. If an application blocks shutdown (unsaved work),
  Windows' normal shutdown semantics apply — the same as shutting down from
  the Start menu.
- The 15-second native countdown dialog is expected and intentional; it is
  your final back-out window.
- Time only aborts shutdowns **it initiated**. A shutdown started from the
  Start menu, another program, or an administrator is never touched.

## Mode 1 — At a specific time

You enter hours and minutes on a **24-hour clock** (for example `23:30`).

### Next-day logic

- If the chosen time is **still ahead today**, it is scheduled for today.
- If the chosen time has **already passed today**, it is automatically
  scheduled for **tomorrow**.

Example: at 23:00 you enter `07:00`. Since 07:00 has already passed, Time
schedules it for **07:00 tomorrow** and shows you:

- the **exact scheduled date and time** (so "tomorrow 07:00" is explicit, not
  a guess), and
- the **time remaining** until then.

This means a specific-time schedule is always at least a few seconds in the
future, and never fires "immediately because the time just passed by a
minute".

## Mode 2 — Countdown

You enter hours, minutes, and seconds (for example `2h 05m`, or `5m`, or
`90s`).

- The app shows the **total duration**, the **target execution time**, and the
  **remaining time**.
- The countdown is measured on a **monotonic clock**, not the wall clock. If
  you change the system time (or it changes via NTP or a time-zone edit), the
  countdown does **not** drift — "5 minutes" really means 5 elapsed minutes.

!!! note "Specific-time schedules do follow the wall clock"

    A specific-time schedule is anchored to the wall clock by definition. The
    monotonic guarantee applies to **countdown** schedules.

## Confirmation and warnings

1. **Confirmation dialog** — before any schedule starts, Time shows a summary
   (mode, action, and when it will run). Nothing is ever armed silently.
2. **Warning notifications** — by default at **5 minutes**, **1 minute**, and
   **10 seconds** before execution. These intervals (and warnings entirely)
   are configurable in [Settings](settings.md).
3. **Icon state** — the tray icon moves from *idle* → *scheduled* → *warning*
   (near execution) → *error* if something fails.

All notifications are native Windows notifications issued through the tray
icon: schedule confirmations, upcoming warnings, cancellations, and failures.

## Cancellation

A schedule can be cancelled at **any point before execution**:

- from the tray menu (**Cancel Scheduled Action**),
- from the main window, or
- during the warning period, right up to execution.

If the action is a shutdown that has already been initiated, cancelling calls
the native `AbortSystemShutdown` — Time's shutdown dialog window (the ~15
seconds) is the last moment a cancellation can win. Time never cancels
shutdowns initiated by anything else.

## Restart recovery

Time persists a small schedule-state file so a schedule survives an app
restart:

- If Time is closed (or crashes) with a schedule pending, the next start
  **offers to restore** it.
- If the schedule's time **already passed** while Time or the computer was
  off, it is reported as **missed** — a notification tells you what was
  missed. It is **never silently executed** after the fact, except:

!!! note "Grace window"

    Within a short grace window after coming due, the schedule still executes
    normally — e.g., a schedule due at 22:00 that you restored at 22:00:30.

## Sleep, hibernate, and missed schedules

!!! warning "Time cannot act while the computer is asleep"

    No application can run code while the machine is asleep. Time is no
    exception — it cannot fire a schedule from a sleeping machine.

What actually happens:

- If a **wall-clock time** (specific-time mode) passes while the computer is
  asleep or powered off, the schedule is reported as **missed** when the
  machine wakes (subject to the grace window above). It is not executed
  retroactively.
- Windows has no mechanism for a userspace tray app to deliver power actions
  from a sleeping machine without **OS-configured wake timers**. Time does not
  configure wake timers.

**If you need a schedule to wake the machine**, configure wake timers in
Windows' power options (an OS setting outside Time's scope) — or use a
**countdown** schedule while the machine is awake, which works reliably until
the moment of sleep.

## Practical recipes

- **"Stop playing at midnight"** — specific time, `00:00`, action: shutdown.
  Started at 23:00 it fires at midnight tonight (a minute later it would roll
  to tomorrow — check the displayed date!).
- **"One more episode"** — countdown, 45 minutes, action: sleep.
- **"Backup window ends 06:00"** — specific time `06:00` while the PC is on
  overnight; the PC sleeps at 06:00.
- **Change of mind** — right-click the tray icon → **Cancel Scheduled
  Action**, then schedule whatever you actually meant.

## Cheat sheet

| Question | Answer |
|---|---|
| Can two schedules run at once? | No — starting a new one offers to replace the old one |
| Does changing the system clock break a countdown? | No — countdowns use a monotonic clock |
| Does a past time fire today? | No — it rolls to tomorrow and the scheduled date is shown |
| Can I cancel a shutdown mid-countdown? | Yes — via the app, which calls `AbortSystemShutdown` (only for its own shutdowns) |
| Does it fire while the PC sleeps? | No — the time is reported as missed on wake |
| Does it fire if Time isn't running? | No — on next start it offers to restore, or reports the schedule as missed |
