# Settings

All settings live in a single JSON file in your user profile:

```text
%APPDATA%\Time\settings.json
```

- Settings are **never** written into the install directory — the executable
  folder stays read-only-safe.
- If the file is missing, corrupt, or contains invalid values, Time **falls
  back safely to defaults** rather than failing to start.
- You can reset everything by deleting the file while Time is closed.

## Setting reference

| Setting | Default | Behavior |
|---|---|---|
| **Start with Windows** | Off | Registers Time under the current user's registry Run key (`HKCU\...\Run`) so it launches at sign-in. No admin rights; nothing is installed system-wide. Off by default — Time only starts with Windows if you ask it to. |
| **Minimize to tray on close** | On | When enabled, closing the main window minimizes Time to the tray and it keeps running. When disabled, closing the window exits the app (and a pending schedule would need restart recovery). |
| **Show notifications** | On | Master switch for native Windows notifications: schedule confirmations, upcoming warnings, cancellations, and failures. |
| **Warning before execution** | On | Enables the pre-execution warning notifications. When on, the warning intervals below are used. |
| **Warning intervals** | 5 minutes, 1 minute, 10 seconds | How far before execution each warning notification is shown. The final (10-second) warning is your last comfortable chance to cancel. |
| **Clock format** | 24-hour | Whether times in the app are displayed on a 12-hour or 24-hour clock. Note: the *specific time* input is entered on a 24-hour clock. |
| **Theme** | System | `Light`, `Dark`, or `System` (follows Windows). Applies to the main window and dialogs. |
| **Remember last scheduling mode** | On | Reopens with the mode (specific time / countdown) you used last. |
| **Remember last action** | On | Reopens with the action (sleep / shutdown) you used last. |

## Where each setting matters

- **Start with Windows** — see [FAQ: stop it from starting with
  Windows](faq.md).
- **Warning intervals** — see the [scheduling guide](scheduling-guide.md)
  for the warning timeline.
- **Minimize to tray on close** — closing the window keeps Time running so the
  schedule can fire; the app must be running for execution (see
  [Troubleshooting](troubleshooting.md)).

## Notes on defaults

- Restoring defaults is safe: Time never fails on a broken settings file —
  invalid or corrupt values are replaced by their defaults on next save.
- Time is fully offline; settings never leave your machine (see
  [Privacy](privacy.md)).
