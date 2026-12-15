# RSA Viewer

Simple Windows text viewer/editor that locks files with a password (Fernet + PBKDF2).

Product name is **RSA Viewer**; files are password-encrypted (not RSA public-key crypto).

## Features

- Main window: text area + **Open** / **Save** / **Save As** (no password field on the main UI)
- Password is requested in a popup only when opening or saving
- Wrong password → cannot decrypt; re-save of an opened file requires the same password
- Launch with a `.rsav` path (e.g. double-click / file association) → Open flow (password popup)

Encrypted files use the `.rsav` extension. Passwords must be at least 4 characters.

## Run from source (Windows)

```powershell
cd path\to\RSA
pip install -r requirements.txt
python -m viewer
# open a file on launch:
python -m viewer path\to\note.rsav
```

## Headless crypto test

```powershell
python viewer\test_crypto_roundtrip.py
```

## Build standalone EXE

```powershell
cd path\to\RSA
pip install -r requirements.txt
.\build_viewer.bat
```

Or manually:

```powershell
pyinstaller --noconfirm --clean --onefile --windowed --name RSAViewer --paths . viewer\app.py
```

### Where the EXE lives

After a successful build:

`dist\RSAViewer.exe`

(full path example: `C:\Users\seoul\Documents\python_code\RSA\dist\RSAViewer.exe`)

```powershell
.\dist\RSAViewer.exe
.\dist\RSAViewer.exe .\note.rsav
```

## Usage

1. Launch the app → empty New document.
2. Type text, then **Save As** → choose `.rsav` → password popup → OK encrypts.
3. **Open** → pick `.rsav` → password popup → OK with wrong password keeps the dialog open and lets you retry; only **Cancel** aborts. Correct password shows decrypted text.
4. Edit and **Save** → password popup; must match the password used to open that file.
