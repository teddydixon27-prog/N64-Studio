# N64 Studio

A Windows desktop front-end for the Mupen64Plus Nintendo 64 emulator.

## What it does
- Organise your own N64 ROM collection.
- Import .z64, .n64 and .v64 files.
- Launch games through a separately installed Mupen64Plus Windows build.
- Configure the emulator executable, fullscreen launch and optional command-line arguments.
- Bind N64 controls to a keyboard or connected SDL-compatible gamepad, including Xbox controllers connected by USB or Bluetooth.
- Build a standalone N64 Studio Windows application with GitHub Actions.

N64 Studio is a front-end, not a new N64 hardware emulator. Actual game emulation is performed by Mupen64Plus.

## Run from source (Windows 10/11, 64-bit)
1. Install Python 3.11 or newer.
2. Open PowerShell in this folder.
3. Run:
   `py -m pip install -r requirements.txt`
4. Run:
   `py main.py`
5. In Settings, select your Mupen64Plus Windows executable.
6. Click Add Games and select your legally obtained ROM files. Double-click a title to launch it.

## Build locally
Run `. build_windows.ps1` from PowerShell (without the space after the dot: `.uild_windows.ps1`).
The executable will be created in `dist\N64 Studio\N64 Studio.exe`.

## Build using GitHub Actions
Push to the main branch or run the workflow manually from the Actions tab. Download the N64-Studio-Windows artifact from the completed workflow run.

## Important
- Mupen64Plus is a separate dependency and is not bundled.
- No ROMs, BIOS files, firmware, copyrighted game assets or emulator binaries are included.
- ROM paths and settings are stored in %APPDATA%\N64Studio\library.json.
- Save states, graphics/audio plugins and controller mapping are handled by the configured Mupen64Plus build; this first release focuses on library management and launching.
