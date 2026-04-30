"""
Luwang Fitness — member registration desktop app (Windows-friendly, cross-platform).
"""
from __future__ import annotations

import os
import re
import shutil
import uuid
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk
from typing import Any

from PIL import Image, ImageTk

import database as db
from paths import app_data_dir


PHOTOS_DIR = os.path.join(str(app_data_dir()), "photos")
DATE_PATTERN = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")


def ensure_photos_dir() -> None:
    os.makedirs(PHOTOS_DIR, exist_ok=True)


def parse_optional_date(text: str) -> date | None:
    t = (text or "").strip()
    if not t:
        return None
    m = DATE_PATTERN.match(t)
    if not m:
        raise ValueError("Join date must be YYYY-MM-DD or empty.")
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return date(y, mo, d)


def copy_photo_to_store(src: str) -> str:
    ensure_photos_dir()
    ext = os.path.splitext(src)[1].lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"):
        ext = ".jpg"
    dest = os.path.join(PHOTOS_DIR, f"{uuid.uuid4().hex}{ext}")
    shutil.copy2(src, dest)
    return dest


class LuwangFitnessApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Luwang Fitness — Member Registration")
        self.minsize(1000, 600)
        self.geometry("1100x700")

        self._photo_preview_ref: Any = None
        self._row_thumbs: dict[str, Any] = {}
        self._selected_photo_path: str | None = None

        db.init_db()

        self._build_ui()
        self._refresh_table()

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # --- Logo / branding ---
        brand = ttk.Frame(self, padding=12)
        brand.grid(row=0, column=0, sticky="ew")
        brand.columnconfigure(1, weight=1)

        logo_frame = ttk.LabelFrame(brand, text="Gym logo (placeholder)", padding=8)
        logo_frame.grid(row=0, column=0, rowspan=2, sticky="ns")
        self._logo_area = tk.Canvas(
            logo_frame, width=160, height=100, highlightthickness=1, highlightbackground="#c0c0c0"
        )
        self._logo_area.pack()
        self._logo_area.create_rectangle(
            2, 2, 158, 98, fill="#f5f5f5", outline="#a0a0a0", dash=(4, 4)
        )
        self._logo_area.create_text(
            80, 50, text="[ Logo ]\nLuwang Fitness", font=("Segoe UI", 11), fill="#666666"
        )

        title = ttk.Label(brand, text="Luwang Fitness", font=("Segoe UI", 20, "bold"))
        title.grid(row=0, column=1, sticky="w", padx=(16, 0))
        subtitle = ttk.Label(brand, text="Member check-in & registration", font=("Segoe UI", 10))
        subtitle.grid(row=1, column=1, sticky="w", padx=(16, 0))

        # --- Main: form | table ---
        main = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        left = ttk.Frame(main, padding=8)
        right = ttk.Frame(main, padding=8)
        main.add(left, weight=0)
        main.add(right, weight=1)

        # Form
        form = ttk.LabelFrame(left, text="New / edit member", padding=10)
        form.pack(fill=tk.BOTH, expand=True)

        r = 0
        ttk.Label(form, text="Photo (optional)").grid(row=r, column=0, sticky="nw", pady=2)
        photo_row = ttk.Frame(form)
        photo_row.grid(row=r, column=1, sticky="ew", pady=2)
        ttk.Button(photo_row, text="Attach photo…", command=self._pick_photo).pack(side=tk.LEFT)
        ttk.Button(photo_row, text="Clear", command=self._clear_photo).pack(side=tk.LEFT, padx=(8, 0))
        r += 1

        self._preview = tk.Label(form, text="(no image)", width=28)
        self._preview.grid(row=r, column=1, sticky="w", pady=4)
        r += 1

        ttk.Label(form, text="Name *").grid(row=r, column=0, sticky="e", pady=2)
        self._name = ttk.Entry(form, width=36)
        self._name.grid(row=r, column=1, sticky="ew", pady=2)
        r += 1

        ttk.Label(form, text="Member ID *").grid(row=r, column=0, sticky="e", pady=2)
        self._member_id = ttk.Entry(form, width=36)
        self._member_id.grid(row=r, column=1, sticky="ew", pady=2)
        r += 1

        ttk.Label(form, text="Address").grid(row=r, column=0, sticky="ne", pady=2)
        self._address = tk.Text(form, width=36, height=4, wrap=tk.WORD, font=("Segoe UI", 9))
        self._address.grid(row=r, column=1, sticky="ew", pady=2)
        r += 1

        ttk.Label(form, text="Join date (optional)").grid(row=r, column=0, sticky="e", pady=2)
        jd = ttk.Frame(form)
        jd.grid(row=r, column=1, sticky="w", pady=2)
        self._join_date = ttk.Entry(jd, width=20)
        self._join_date.pack(side=tk.LEFT)
        ttk.Label(jd, text="Format: YYYY-MM-DD", foreground="gray").pack(side=tk.LEFT, padx=(8, 0))
        r += 1

        btn_row = ttk.Frame(form)
        btn_row.grid(row=r, column=0, columnspan=2, pady=12, sticky="e")
        ttk.Button(btn_row, text="Save member", command=self._save_member).pack(side=tk.RIGHT)
        ttk.Button(btn_row, text="Delete selected", command=self._delete_selected).pack(
            side=tk.RIGHT, padx=(0, 8)
        )

        form.columnconfigure(1, weight=1)

        # Table + search
        search_f = ttk.LabelFrame(right, text="Search members", padding=8)
        search_f.pack(fill=tk.X)
        ttk.Label(search_f, text="Search (name, ID, address, join date):").pack(side=tk.LEFT)
        self._search = ttk.Entry(search_f, width=50)
        self._search.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 8))
        self._search.bind("<KeyRelease>", lambda e: self._refresh_table())
        ttk.Button(search_f, text="Clear", command=self._clear_search).pack(side=tk.LEFT)

        table_frame = ttk.LabelFrame(right, text="Members", padding=4)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(8, 0))

        cols = ("name", "member_id", "address", "join_date")
        self._tree = ttk.Treeview(
            table_frame,
            columns=cols,
            show="tree headings",
            height=20,
        )
        self._tree.heading("#0", text="Photo")
        self._tree.column("#0", width=56, minwidth=48, stretch=False)
        self._tree.heading("name", text="Name")
        self._tree.heading("member_id", text="Member ID")
        self._tree.heading("address", text="Address")
        self._tree.heading("join_date", text="Join date")
        self._tree.column("name", width=160)
        self._tree.column("member_id", width=100)
        self._tree.column("address", width=220)
        self._tree.column("join_date", width=100)

        vsb = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self._tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self._tree.xview)
        self._tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

    def _clear_search(self) -> None:
        self._search.delete(0, tk.END)
        self._refresh_table()

    def _pick_photo(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose member photo",
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                ("All", "*.*"),
            ],
        )
        if not path:
            return
        self._selected_photo_path = path
        self._show_preview(path)

    def _show_preview(self, path: str) -> None:
        try:
            img = Image.open(path)
            img.thumbnail((120, 120), Image.Resampling.LANCZOS)
            self._photo_preview_ref = ImageTk.PhotoImage(img)
            self._preview.configure(image=self._photo_preview_ref, text="")
        except OSError as e:
            messagebox.showerror("Image error", f"Could not open image:\n{e}")
            self._selected_photo_path = None
            self._photo_preview_ref = None
            self._preview.configure(image="", text="(invalid image)")

    def _clear_photo(self) -> None:
        self._selected_photo_path = None
        self._photo_preview_ref = None
        self._preview.configure(image="", text="(no image)")

    def _save_member(self) -> None:
        name = self._name.get().strip()
        member_id = self._member_id.get().strip()
        address = self._address.get("1.0", tk.END).strip()
        join_text = self._join_date.get().strip()

        if not name or not member_id:
            messagebox.showwarning("Validation", "Name and Member ID are required.")
            return

        try:
            jd = parse_optional_date(join_text)
        except ValueError as e:
            messagebox.showwarning("Validation", str(e))
            return

        stored: str | None = None
        if self._selected_photo_path and os.path.isfile(self._selected_photo_path):
            try:
                stored = copy_photo_to_store(self._selected_photo_path)
            except OSError as e:
                messagebox.showerror("File error", f"Could not save photo:\n{e}")
                return

        try:
            db.add_member(name, member_id, address, jd, stored)
        except Exception as e:
            err = str(e).lower()
            if "unique" in err:
                messagebox.showerror("Duplicate", f"Member ID '{member_id}' is already registered.")
            else:
                messagebox.showerror("Database error", str(e))
            if stored and os.path.isfile(stored):
                try:
                    os.remove(stored)
                except OSError:
                    pass
            return

        self._name.delete(0, tk.END)
        self._member_id.delete(0, tk.END)
        self._address.delete("1.0", tk.END)
        self._join_date.delete(0, tk.END)
        self._clear_photo()
        self._refresh_table()
        messagebox.showinfo("Saved", "Member saved successfully.")

    def _refresh_table(self) -> None:
        for iid in self._tree.get_children():
            self._tree.delete(iid)
        self._row_thumbs.clear()

        q = self._search.get()
        rows = db.search_members(q)
        # Must exist before any tree insert (all rows use this when no photo).
        self._get_empty_tree_image()
        empty_img = self._empty_thumb
        for row in rows:
            iid = str(row["id"])
            photo_path = row.get("photo_path")
            if photo_path and os.path.isfile(photo_path):
                try:
                    img = Image.open(photo_path)
                    img.thumbnail((40, 40), Image.Resampling.LANCZOS)
                    ph = ImageTk.PhotoImage(img)
                    self._row_thumbs[iid] = ph
                    self._tree.insert(
                        "",
                        "end",
                        iid=iid,
                        image=ph,
                        values=(
                            row["name"] or "",
                            row["member_id"] or "",
                            (row["address"] or "").replace("\n", " "),
                            row["join_date"] or "",
                        ),
                    )
                except OSError:
                    self._tree.insert(
                        "",
                        "end",
                        iid=iid,
                        image=empty_img,
                        values=(
                            row["name"] or "",
                            row["member_id"] or "",
                            (row["address"] or "").replace("\n", " "),
                            row["join_date"] or "",
                        ),
                    )
            else:
                self._tree.insert(
                    "",
                    "end",
                    iid=iid,
                    image=empty_img,
                    values=(
                        row["name"] or "",
                        row["member_id"] or "",
                        (row["address"] or "").replace("\n", " "),
                        row["join_date"] or "",
                    ),
                )

    def _get_empty_tree_image(self) -> Any:
        if not hasattr(self, "_empty_thumb"):
            im = Image.new("RGB", (40, 40), (230, 230, 230))
            self._empty_thumb = ImageTk.PhotoImage(im)
        return self._empty_thumb

    def _delete_selected(self) -> None:
        sel = self._tree.selection()
        if not sel:
            messagebox.showinfo("Delete", "Select a row in the table first.")
            return
        iid = sel[0]
        if not messagebox.askyesno("Confirm", "Delete this member from the database?"):
            return
        db.delete_member(int(iid))
        self._refresh_table()


def main() -> None:
    app = LuwangFitnessApp()
    app.mainloop()


if __name__ == "__main__":
    main()
