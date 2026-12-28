# Mafateeh

[GPL-3](LICENSE) · [README (English)](README.md) · [README بالعربية](README.ar.md)

A lightweight Windows app for assigning keyboard shortcuts to applications and files. Mafateeh includes a multilingual interface and light and dark themes.

## Features

- Assign a keyboard shortcut to an application or file.
- Interface languages: Arabic, English, French, Spanish, Russian, and Chinese.
- Light and dark themes.
- Global keyboard shortcuts through Windows APIs.

## Run from source

Requires Windows and Python 3.10 or newer.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py mafateeh.py
```

You can also run `run.bat`.

## Build the EXE

Run `build.bat`. PyInstaller creates a single-file executable at `dist/Mafateeh.exe`.

## Dependencies

- PySide6-Essentials
- pywin32 (Windows only)
- PyInstaller (build only; installed by `build.bat`)

## License

Licensed under the GNU General Public License v3.0 only. See `LICENSE`.

For Arabic instructions, see [README.ar.md](README.ar.md).
