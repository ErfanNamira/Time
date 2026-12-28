# Getting started

This page walks you through your first schedule — from launching the app to
waking up to a PC that put itself to sleep.

## 1. Start Time

Run `Time.exe`. **Nothing opens as a window** — that is intentional. Time
starts directly in the **system tray** (the notification area next to the
clock).

If you don't see the icon, click the small chevron (`^`) in the tray to reveal
hidden icons; see [Troubleshooting](troubleshooting.md#tray-icon-missing) for
how to pin it permanently.

## 2. Open the main window

- **Left-click or double-click** the tray icon, or
- **right-click** the icon and choose the window entry from the context menu.

The main window shows the two scheduling modes side by side, the action to
perform, and the state of any active schedule.

## 3. Schedule your first action

Example: put the PC to sleep in 30 minutes.

1. Select the **Countdown** mode.
2. Set **hours = 0, minutes = 30** (seconds are optional precision).
3. Choose the action: **Sleep**.
4. Click **Schedule** (or equivalent start button).
5. A **confirmation dialog** summarizes the plan — total duration, the target
   execution time, and the action. Confirm it.

That's it. Time tells you:

- the **total duration** you entered,
- the **exact execution time** it computed, and
- the **remaining time**, counting down.

## 4. Watch the notifications

By default, Time warns you **5 minutes**, **1 minute**, and **10 seconds**
before the action fires, using native Windows notifications. The tray icon
also changes to a warning state close to execution.

If a notification's "cancel" moment catches you, you can still cancel — see
below.

## 5. Cancel (any time before execution)

Any of these stops the schedule:

- **Tray menu** — right-click the tray icon and choose **Cancel Scheduled
  Action**.
- **Main window** — use the cancel control while a schedule is active.
- During the **warning period**, the same options apply up to the moment of
  execution.

For a shutdown that has already been initiated, Time calls
`AbortSystemShutdown` — but only for shutdowns it started itself.

## 6. Replace an existing schedule

If a schedule is already active and you start a new one, Time asks whether to
**replace** it. There is never more than one active schedule.

## 7. Close the window — the schedule keeps running

Closing the main window **minimizes to the tray** (by default). Time keeps
running and the schedule still fires.

To exit Time completely, use **Quit** in the tray's right-click menu. Note
that a schedule can only fire while Time is running — if you quit before it
executes, on the next start Time offers to **restore** the pending schedule
(it is reported as *missed* if its time already passed while Time or the
computer was off).

## 8. Optional — start with Windows

Enable **Start with Windows** in the main window's settings if you want Time
available from boot. It is **off by default** and uses only the current user's
registry — no admin rights, no services.

---

## Where to go next

- [Scheduling guide](scheduling-guide.md) — the details of both modes, missed
  schedules, and the sleep limitation.
- [Settings](settings.md) — notifications, themes, 12/24-hour clock.
- [FAQ](faq.md) — quick answers.
