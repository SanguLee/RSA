"""RSA Viewer — simple password-locked text editor for Windows."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Optional

from viewer.crypto import CryptoError, decrypt_bytes, encrypt_text


class RSAViewerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("RSA Viewer")
        self.geometry("720x520")
        self.minsize(480, 360)

        self._current_path: Optional[str] = None
        self._session_password: Optional[str] = None
        self._dirty = False

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        toolbar = ttk.Frame(self, padding=(8, 8, 8, 4))
        toolbar.pack(fill=tk.X)

        ttk.Button(toolbar, text="Open", command=self.open_file).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(toolbar, text="Save", command=self.save_file).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(toolbar, text="Save As", command=self.save_file_as).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(toolbar, text="Password:").pack(side=tk.LEFT)
        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(toolbar, textvariable=self.password_var, show="*", width=28)
        self.password_entry.pack(side=tk.LEFT, padx=(4, 0))

        text_frame = ttk.Frame(self, padding=(8, 4, 8, 8))
        text_frame.pack(fill=tk.BOTH, expand=True)

        self.text = tk.Text(text_frame, wrap=tk.WORD, undo=True)
        scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.text.bind("<<Modified>>", self._on_text_modified)

        self.status_var = tk.StringVar(value="New file — enter text, set a password, then Save.")
        ttk.Label(self, textvariable=self.status_var, anchor=tk.W, padding=(8, 0, 8, 8)).pack(fill=tk.X)

    def _on_text_modified(self, _event=None) -> None:
        if self.text.edit_modified():
            self._dirty = True
            self.text.edit_modified(False)

    def _password(self) -> str:
        return self.password_var.get()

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
        password = self._password()
        if not password:
            messagebox.showerror("Password required", "Enter the password before opening.", parent=self)
            return
        try:
            with open(path, "rb") as fh:
                data = fh.read()
            plaintext = decrypt_bytes(data, password)
        except CryptoError as exc:
            messagebox.showerror("Cannot open", str(exc), parent=self)
            return
        except OSError as exc:
            messagebox.showerror("Cannot open", f"Could not read file:\n{exc}", parent=self)
            return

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
        # New path: password field becomes the new lock password.
        self._write_encrypted(path, require_match_session=False)

    def _write_encrypted(self, path: str, require_match_session: bool) -> None:
        password = self._password()
        if not password:
            messagebox.showerror("Password required", "Enter a password before saving.", parent=self)
            return
        if require_match_session:
            if self._session_password is None:
                messagebox.showerror(
                    "Cannot save",
                    "Open the file with the correct password before saving.",
                    parent=self,
                )
                return
            if password != self._session_password:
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


def main() -> None:
    app = RSAViewerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
