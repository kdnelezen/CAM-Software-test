# CAM-Software-test

Testing CAM software development.

## Easy installation on Linux Mint

1. On this GitHub page, click **Code**, then **Download ZIP**.
2. Extract the ZIP file and open the extracted folder.
3. Right-click inside the folder and choose **Open in Terminal**.
4. Type `bash install.sh` and press Enter. Enter your computer's login
   password if asked; the password will not appear as you type.
5. When it says installation is complete, open **CAM Software Test** from
   your application menu.

The installer needs an internet connection. It installs the required system
packages and sets up the application for your account. To remove the app,
open a terminal in the same folder and run `bash uninstall.sh`. Your CAD and
G-code files will not be removed.

This installer is intended for Linux Mint 21 and newer. It is an early test
version of the application, not a finished production release.

## CAM Software Build Test

Starter repository for a CAM software project that imports 3D CAD files, generates machining toolpaths, and outputs controller-ready G-code.

## Goal

Build a CAM application that can:
- Import 3D CAD geometry
- Define stock, tools, and machine setup
- Generate toolpaths for common milling operations
- Simulate operations before export
- Post-process into G-code for selected CNC controllers

## MVP Scope

The first version should support:
- Single 3D CAD input format
- 3-axis milling
- Basic operations:
  - facing
  - pocketing
  - profiling
  - drilling
  - simple finishing passes
- One G-code post-processor
- Basic toolpath preview or backplot

## Current Implementation

This repository includes a modular Python CAM pipeline under `src/cam` that supports:

- CAD parsing for STL (ASCII + binary) and OBJ
- Extensible parser registry for future formats (DXF/STEP/etc.)
- Geometry analysis and mesh validation
- Roughing, finishing, and adaptive toolpath generation
- Machine profiles:
  - 2-axis mill
  - 3-axis mill
  - 4-axis mill
  - 2-axis lathe
- G-code generation with tool change, spindle, feed, and export support
- API + CLI workflow for file selection, machine selection, and parameter configuration
- A Tkinter desktop app with a graphical preview of generated G-code toolpaths

## Quick start

### CLI

```bash
python -m src.cam.cli input.stl output.nc --machine 3_axis_mill --tool-number 2 --tool-diameter 8.0
```

### Desktop entrypoint

```bash
PYTHONPATH=src python -m cam
```

Select a CAD file and job settings, then choose **Preview** to see the generated
G-code without writing a file. Export also displays the exported toolpath. The
preview is a snapshot: generate it again after changing settings. It shows an
X/Y view for mills and X/Z for the lathe, with blue feed moves and dashed orange
rapid moves. Points indicate moves perpendicular to the selected view. The
initial machine position is unknown and is not drawn. This is a 2D backplot of
this application's generated G-code, not a machining simulation or collision check.

## Testing installers

These are **test installers only**. Code-signing, notarization, and store-ready distribution are intentionally out of scope for now.

### Alternative Linux packages

For x86-64 Linux Mint 21 or newer, download `linux-installers` from a
successful **Build test installers** run in the repository's **Actions** tab
and extract the downloaded artifact. Choose one of:

- **Flatpak (installed in the application menu):**
  ```bash
  sudo apt install flatpak
  flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
  flatpak install --user flathub org.freedesktop.Platform//23.08
  flatpak install --user --bundle build/CAMSoftware.flatpak
  flatpak run io.github.kdnelezen.CAMSoftware
  ```
- **AppImage (portable, no installation required):**
  ```bash
  chmod +x build/CAMSoftware-x86_64.AppImage
  ./build/CAMSoftware-x86_64.AppImage
  ```
  If FUSE is unavailable, run it with
  `APPIMAGE_EXTRACT_AND_RUN=1 ./build/CAMSoftware-x86_64.AppImage` instead.

Run the commands from the extracted artifact directory; adjust the paths if
you moved the files. The Flatpak needs the Flathub runtime and grants access to
host files for CAD import and G-code export.

### Shared app build

```bash
pip install -r requirements.txt pyinstaller
# Linux desktop packaging also needs python3-tk installed
python scripts/build_pyinstaller.py --clean
```

PyInstaller outputs a reproducible one-folder app in `dist/CAMSoftware/`.

### Option A

#### Windows: Inno Setup

```powershell
python scripts/build_pyinstaller.py --clean
./scripts/build_inno.ps1
```

Result: `build/windows/inno/CAMSoftwareSetup.exe`

#### Linux: Flatpak

```bash
python scripts/build_pyinstaller.py --clean
flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
flatpak install -y flathub org.freedesktop.Platform//23.08 org.freedesktop.Sdk//23.08
bash scripts/build_flatpak.sh
```

Result: `build/CAMSoftware.flatpak`

### Option B

#### Windows: NSIS

```powershell
python scripts/build_pyinstaller.py --clean
./scripts/build_nsis.ps1
```

Result: `build/windows/nsis/CAMSoftwareSetup-NSIS.exe`

#### Linux: AppImage

```bash
python scripts/build_pyinstaller.py --clean
APPIMAGETOOL=/path/to/appimagetool bash scripts/build_appimage.sh
```

Result: `build/CAMSoftware-x86_64.AppImage`

### CI artifacts

GitHub Actions now includes a `Build test installers` workflow that runs on push and manual dispatch, builds:
- Windows PyInstaller output + Inno Setup installer + NSIS installer
- Linux PyInstaller output + Flatpak bundle + AppImage

and uploads the generated artifacts for installation testing.
The Linux packages are built on Ubuntu 22.04 for compatibility with Linux
Mint 21 and newer, and CI checks that both open a desktop window.

See `docs/packaging.md` for prerequisites, troubleshooting, and local testing steps.
