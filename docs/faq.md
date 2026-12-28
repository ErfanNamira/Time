# Frequently asked questions

## Does Time need administrator rights?

**No.** Time runs as a normal user:

- Its "Start with Windows" option uses the *current user's* registry Run key
  (`HKCU`), not the machine-wide one.
- Sleep and shutdown are invoked through native Windows APIs that standard
  users can call on default systems.

The only situation where a shutdown could fail is a restrictive system policy
that removes the shutdown privilege from your user — see
[Troubleshooting](troubleshooting.md#shutdown-failed).

## Does Time work while the computer is asleep?

**No — and no app can.** A sleeping computer runs no code. If a scheduled
wall-clock time passes while the machine is asleep or powered off, Time
reports the schedule as **missed** when the computer wakes (within a short
grace window it still executes). It never silently executes long after the
fact.

The only way for a machine to act at a specific time from sleep is an
**OS-configured wake timer** — a Windows power setting that Time does not
touch. For details, see
[Scheduling guide: sleep and missed schedules](scheduling-guide.md#sleep-hibernate-and-missed-schedules).

## Where are my settings stored?

In a plain JSON file in your user profile:

```text
%APPDATA%\Time\settings.json
```

Nothing is ever written into the program's install folder. If the file is
missing or corrupt, Time safely falls back to defaults. You can delete the
file (while Time is closed) to reset all settings.

## How do I stop Time from starting with Windows?

Two equivalent ways:

- In Time: open the main window and turn off **Start with Windows** in
  settings. This removes the entry from the registry Run key.
- In Windows: open **Settings > Apps > Startup** (or Task Manager's Startup
  tab) and disable Time there.

Since Time uses only the per-user `HKCU` Run key, no admin rights are needed
either way.

## Why does a shutdown show a Windows countdown dialog?

Because Time uses the native, **non-forced** shutdown API
(`InitiateSystemShutdownEx`). Before Windows shuts down it displays its own
short countdown dialog (about 15 seconds), giving:

- open applications a chance to close cleanly and save work, and
- you a final chance to cancel — cancelling in Time calls
  `AbortSystemShutdown`.

This dialog is by design; a forced shutdown that skips it would risk your
unsaved work. Note that Time only cancels shutdowns **it** initiated.

## Is my data collected?

**No.** Time is fully offline: no telemetry, no analytics, no crash reports,
no accounts, no advertising, and no network requests of any kind. The only
data on disk is your local settings file (and a small schedule-state file
used for restart recovery). Nothing ever leaves your machine. See
[Privacy](privacy.md).

## Why doesn't the app appear as a window when it starts?

Time is a **tray application**. At launch it places an icon in the
notification area (next to the clock) and stays out of the way — that's the
point. To open the main window, **left-click or double-click** the tray icon
(or right-click for the menu). If you can't find the icon, see
[Troubleshooting: tray icon missing](troubleshooting.md#tray-icon-missing).

## Can I schedule a hibernate, restart, or lock?

No. Time supports exactly two actions: **sleep** (S3) and **shutdown**. There
are no hibernate, restart, lock, or log-off actions, and no wake timers.

## Is Time free? Where does it come from?

Time is free and open-source software under the **MIT license**. The
repository is named *TimeTray*. There are no published releases — the
`Time.exe` executable is built by a manually triggered workflow on the
repository's Actions page (see [Installation](installation.md)).
