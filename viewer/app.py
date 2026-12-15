"""RSA Viewer — simple password-locked text editor for Windows."""

from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional

from viewer.crypto import CryptoError, decrypt_bytes, encrypt_text, is_encrypted_file

MIN_PASSWORD_LEN = 4


def validate_password(password: str) -> Optional[str]:
    """Return an error message if the password fails basic rules, else None."""
    if not password:
        return "Password is required."
    if len(password) < MIN_PASSWORD_LEN:
        return f"Password must be at least {MIN_PASSWORD_LEN} characters."
    return None


def check_open_password(data: bytes, password: str) -> Optional[str]:
    """Return an error message if password cannot open the payload, else None."""
    err = validate_password(password)
    if err:
        return err
    try:
        decrypt_bytes(data, password)
    except CryptoError as exc:
        return str(exc)
    return None


class PasswordDialog(tk.Toplevel):
    """Modal password prompt with OK / Cancel.

    If ``check`` is set, OK keeps the dialog open whenever ``check(password)``
    returns an error string. Only a passing check or Cancel closes it.
    """

    def __init__(
        self,
        parent: tk.Tk,
        title: str,
        prompt: str,
        check: Optional[Callable[[str], Optional[str]]] = None,
    ) -> None:
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result: Optional[str] = None
        self._check = check

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text=prompt).pack(anchor=tk.W)
        self._var = tk.StringVar()
        self._entry = ttk.Entry(frame, textvariable=self._var, show="*", width=36)
        self._entry.pack(fill=tk.X, pady=(8, 12))
        self._entry.focus_set()

        buttons = ttk.Frame(frame)
        buttons.pack(anchor=tk.CENTER)
        ttk.Button(buttons, text="OK", command=self._on_ok).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(buttons, text="Cancel", command=self._on_cancel).pack(side=tk.LEFT)

        self.bind("<Return>", lambda _e: self._on_ok())
        self.bind("<Escape>", lambda _e: self._on_cancel())
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

        self.update_idletasks()
        px = parent.winfo_rootx() + max(0, (parent.winfo_width() - self.winfo_width()) // 2)
        py = parent.winfo_rooty() + max(0, (parent.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{px}+{py}")

        self.wait_window(self)

    def _on_ok(self) -> None:
        password = self._var.get()
        if self._check is not None:
            err = self._check(password)
            if err:
                messagebox.showerror(self.title(), err, parent=self)
                self._entry.selection_range(0, "end")
                self._entry.focus_set()
                return
        self.result = password
        self.destroy()

    def _on_cancel(self) -> None:
        self.result = None
        self.destroy()


class RSAViewerApp(tk.Tk):
    def __init__(self, open_path: Optional[str] = None) -> None:
        super().__init__()
        self.title("RSA Viewer")
        self.geometry("720x520")
        self.minsize(480, 360)

        self._current_path: Optional[str] = None
        self._session_password: Optional[str] = None
        self._dirty = False

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        if open_path:
            self.after(50, lambda: self.open_path(open_path))

    def _build_ui(self) -> None:
        toolbar = ttk.Frame(self, padding=(8, 8, 8, 4))
        toolbar.pack(fill=tk.X)

        ttk.Button(toolbar, text="Open", command=self.open_file).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(toolbar, text="Save", command=self.save_file).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(toolbar, text="Save As", command=self.save_file_as).pack(side=tk.LEFT)

        text_frame = ttk.Frame(self, padding=(8, 4, 8, 8))
        text_frame.pack(fill=tk.BOTH, expand=True)

        self.text = tk.Text(text_frame, wrap=tk.WORD, undo=True)
        scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.text.bind("<<Modified>>", self._on_text_modified)

        self.status_var = tk.StringVar(value="New file — edit text, then Save / Save As (password asked then).")
        ttk.Label(self, textvariable=self.status_var, anchor=tk.W, padding=(8, 0, 8, 8)).pack(fill=tk.X)

    def _on_text_modified(self, _event=None) -> None:
        if self.text.edit_modified():
            self._dirty = True
            self.text.edit_modified(False)

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)

    def _confirm_discard(self) -> bool:
        if not self._dirty:
            return True
        return messagebox.askyesno(
            "Unsaved changes",
            "Discard unsaved changes?",
            parent=self,
        )

    def _ask_password(
        self,
        title: str,
        prompt: str,
        check: Optional[Callable[[str], Optional[str]]] = None,
    ) -> Optional[str]:
        dialog = PasswordDialog(self, title, prompt, check=check)
        return dialog.result

    def open_file(self) -> None:
        if not self._confirm_discard():
            return
        path = filedialog.askopenfilename(
            parent=self,
            title="Open encrypted file",
            filetypes=[("RSA Viewer files", "*.rsav"), ("All files", "*.*")],
        )
        if not path:
            return
        self.open_path(path)

    def open_path(self, path: str) -> None:
        """Open-flow used by menu Open and by launch with a file argument."""
        path = os.path.abspath(path)
        if not os.path.isfile(path):
            messagebox.showerror("Cannot open", f"File not found:\n{path}", parent=self)
            return
        if not path.lower().endswith(".rsav") or not is_encrypted_file(path):
            messagebox.showerror(
                "Cannot open",
                "Not an RSA Viewer file (.rsav with valid header).",
                parent=self,
            )
            return

        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            messagebox.showerror("Cannot open", f"Could not read file:\n{exc}", parent=self)
            return

        # Wrong password keeps this dialog open; only Cancel exits the open flow.
        password = self._ask_password(
            "Open file",
            "Enter the password for this file:",
            check=lambda pw: check_open_password(data, pw),
        )
        if password is None:
            self._set_status("Open cancelled.")
            return

        plaintext = decrypt_bytes(data, password)

        self.text.delete("1.0", tk.END)
        self.text.insert("1.0", plaintext)
        self.text.edit_modified(False)
        self._dirty = False
        self._current_path = path
        self._session_password = password
        self.title(f"RSA Viewer — {path}")
        self._set_status(f"Opened: {path}")

    def save_file(self) -> None:
        if self._current_path is None:
            self.save_file_as()
            return
        self._write_encrypted(self._current_path, require_match_session=True)

    def save_file_as(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Save encrypted file",
            defaultextension=".rsav",
            filetypes=[("RSA Viewer files", "*.rsav"), ("All files", "*.*")],
        )
        if not path:
            return
        if not path.lower().endswith(".rsav"):
            path = path + ".rsav"
        self._write_encrypted(path, require_match_session=False)

    def _write_encrypted(self, path: str, require_match_session: bool) -> None:
        password = self._ask_password("Save file", "Enter a password to encrypt this file:")
        if password is None:
            self._set_status("Save cancelled.")
            return

        err = validate_password(password)
        if err:
            messagebox.showerror("Cannot save", err, parent=self)
            return

        if require_match_session:
            if self._session_password is None or password != self._session_password:
                messagebox.showerror(
                    "Wrong password",
                    "Password does not match the one used to open this file. Save refused.",
                    parent=self,
                )
                return

        plaintext = self.text.get("1.0", "end-1c")
        try:
            payload = encrypt_text(plaintext, password)
            with open(path, "wb") as fh:
                fh.write(payload)
        except CryptoError as exc:
            messagebox.showerror("Cannot save", str(exc), parent=self)
            return
        except OSError as exc:
            messagebox.showerror("Cannot save", f"Could not write file:\n{exc}", parent=self)
            return

        self._current_path = path
        self._session_password = password
        self._dirty = False
        self.text.edit_modified(False)
        self.title(f"RSA Viewer — {path}")
        self._set_status(f"Saved: {path}")

    def _on_close(self) -> None:
        if self._confirm_discard():
            self.destroy()


def main(argv: Optional[list[str]] = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    open_path = args[0] if args else None
    app = RSAViewerApp(open_path=open_path)
    app.mainloop()


if __name__ == "__main__":
    main()
