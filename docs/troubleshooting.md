# Troubleshooting

## Tray icon missing

**Symptom:** Time seems to be running (or you just started it) but there is no
icon in the notification area.

**Fixes:**

1. Click the **chevron** (`^`) in the tray — Windows hides less-used icons by
   default. Drag the Time icon out of the popup onto the taskbar so it is
   always visible.
2. **Explorer restarted** (or crashed): tray icons from running apps can
   vanish. Quit Time from its main window or context menu if reachable, or via
   Task Manager, then start it again.
3. Check **Task Manager** for a running `Time.exe`. If it is running without
   an icon, restarting the app restores the tray icon.

!!! tip "The app really is there"

    Time is tray-first: launching it produces no window, only a tray icon.
    If no icon is visible, it is almost always hidden behind the chevron.

## Notifications not appearing

**Symptom:** schedules work, but you never see warning or confirmation
notifications.

**Fixes:**

1. **Focus Assist / Do not disturb**: Windows suppresses notifications while
   enabled. Open **Settings > System > Notifications** (or the quick-settings
   tile for Focus/Do not disturb) and disable it, or add an exception.
2. Check that **notifications are enabled for the app** in Windows'
   notification settings.
3. Make sure **Show notifications** is enabled in Time's settings (see
   [Settings](settings.md)).

## "Shutdown failed"

**Symptom:** a notification reports that the shutdown failed.

**Cause:** the shutdown API requires the standard shutdown privilege
(`SeShutdownPrivilege`). On default Windows systems, regular users have it —
but a corporate/group policy can remove it, or the machine may forbid shutdown
in its current state.

**Fixes:**

1. Try the action again — transient states can occasionally cause failures.
2. On a managed machine, ask your administrator whether user shutdown rights
   (`SeShutdownPrivilege`) are restricted by policy. Sleep may still work
   even when shutdown is blocked.

## Second launch does nothing

**Symptom:** starting `Time.exe` a second time doesn't open a window.

**That is correct behavior.** Time is **single-instance**: the second launch
detects the running copy, brings up its main window, and exits. There is never
more than one tray icon or schedule.

If the window didn't come to the front, left-click the tray icon.

## The schedule didn't fire — was Time running?

A schedule executes **only while Time is running**. If you quit Time (tray
menu > Quit) or it was never started, the schedule cannot fire. On the next
start, Time offers to restore a pending schedule — and reports it as
**missed** if its time already passed while Time or the computer was off.

Also note: closing the main window does **not** quit Time (it minimizes to the
tray by default). If you disabled "minimize to tray on close" in settings,
closing the window does quit the app — which also ends any pending schedule.

Related: the computer being **asleep** is a different case — see
[Scheduling guide: sleep and missed schedules](scheduling-guide.md#sleep-hibernate-and-missed-schedules).

## A scheduled time passed during sleep or shutdown

Expected: a wall-clock schedule that comes due while the machine is off or
asleep is reported as **missed** when the computer wakes (within a short grace
window it still executes). Time never silently executes a long-overdue
schedule after a reboot. See the
[scheduling guide](scheduling-guide.md#restart-recovery) for the full rules.

## Resetting or recovering settings

**Symptom:** settings seem wrong, or the settings file is corrupt.

Time is built to fail safe: a missing, corrupt, or partially invalid
`%APPDATA%\Time\settings.json` falls back to defaults — the app still starts.

To reset everything:

1. Quit Time (tray menu > Quit).
2. Delete `%APPDATA%\Time\settings.json`.
3. Start Time — it recreates the file with defaults.

!!! note "Nothing precious is lost"

    The file contains only preferences and the small schedule-state used for
    restart recovery. Deleting it cannot break the app.
