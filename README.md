# RSA Viewer

Simple Windows text viewer/editor that locks files with a password (Fernet + PBKDF2).

Product name is **RSA Viewer**; files are password-encrypted (not RSA public-key crypto).

## Features

- Text area for plaintext
- Password field
- **Open** / **Save** / **Save As**
- Wrong password → cannot decrypt; re-save of an opened file requires the same password

Encrypted files use the `.rsav` extension.

## Run from source (Windows)

```powershell
cd path\to\RSA
pip install -r requirements.txt
python -m viewer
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

Double-click `RSAViewer.exe`, or run it from PowerShell:

```powershell
.\dist\RSAViewer.exe
```

## Usage

1. Type text (e.g. `id:helloworld, pw:no_matter_WHAT^^`).
2. Enter a password (e.g. `@Marceline12`).
3. **Save As** → choose a `.rsav` file.
4. **Open** the file later with the same password to edit; wrong password fails.
5. **Save** keeps using the open-session password; a mismatched password field is refused.
