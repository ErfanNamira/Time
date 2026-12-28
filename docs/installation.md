# Installation

## System requirements

| Requirement | Details |
|---|---|
| Operating system | Windows 10 or Windows 11, 64-bit |
| Privileges | No administrator rights required |
| Internet | Only needed to download the executable or source; the app itself is fully offline |
| License | MIT — free and open source |

Time ships as a single executable, **`Time.exe`**. There are three ways to get
it running.

!!! warning "Time is not on PyPI"

    The app is distributed as a Windows executable (or built from source). Do
    **not** `pip install` Time itself — any package with a similar name on
    PyPI is not this app. `pip` is only used to install the *dependencies*
    when building or running from source.

## Option 1 — Download the executable (release or build workflow)

A **manually triggered** GitHub Actions workflow builds `Time.exe` on a
Windows runner — it runs the test suite and PyInstaller, uploads a build
artifact, **and publishes the executable as a GitHub Release tagged with the
app version** (e.g. `v0.1.0`).

Step by step:

1. Open the repository's **Actions** page (in the repository on GitHub).
2. In the left sidebar, select the **"Build Windows Executable"** workflow.
3. Click the **Run workflow** button, pick the branch you want (usually the
   default branch), and confirm. The build starts.
4. When the run finishes, get the executable from the
   **Releases** page: download `Time.exe` from the release tagged with the
   current app version (no GitHub login needed).
   Alternatively, open the finished run and download the **`Time-Windows-x64`**
   artifact from the **Artifacts** section — but artifacts require being
   signed in to GitHub and expire after 30 days.
5. Put `Time.exe` in a folder of your choice — for example
   `C:\Tools\Time\` — and run it.

!!! tip "Re-running the workflow"

    Re-running the build for the same app version refreshes that version's
    release assets instead of creating duplicates. Bumping
    `__version__` in `src/time_app/__init__.py` produces the next tag
    (e.g. `v0.2.0`).

!!! tip "Antivirus / SmartScreen"

    The executable is unsigned, so Windows SmartScreen may show a warning the
    first time you run it. This is normal for unsigned open-source builds.
    Alternatively, build it yourself (Option 2) so you know exactly what went
    into the binary.

Once started, Time lives in the system tray — see
[Getting started](getting-started.md).

## Option 2 — Build the executable locally

If you prefer to build your own binary (requires Python 3.12 on Windows):

1. Get the source. Either clone the repository:

    ```console
    git clone <repository-url>
    cd TimeTray
    ```

    …or download and extract the source archive from the repository page.

2. Install the dependencies (including development requirements):

    ```console
    pip install -r requirements.txt -r requirements-dev.txt
    ```

3. Build with PyInstaller:

    ```console
    pyinstaller Time.spec
    ```

4. The finished executable is at **`dist/Time.exe`**. You can move it wherever
   you like; it does not need to stay in the build folder.

## Option 3 — Run from source

For trying out the latest development state, or for contributing:

1. Make sure **Python 3.12** is installed.
2. Clone or download the source as above.
3. Install the runtime dependencies and start the app from the `src` directory:

    ```console
    pip install -r requirements.txt
    cd src
    python -m time_app.main
    ```

The app starts directly in the system tray — open the main window by
left-clicking (or double-clicking) the tray icon.

!!! tip "Updating"

    Time does not auto-update. To update, repeat the download or build steps
    with a newer version and replace the old `Time.exe`.
