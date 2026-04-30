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

from PIL import Image, ImageOps, ImageTk

from tkcalendar import Calendar

import database as db
from paths import app_data_dir, logo_image_paths


PHOTOS_DIR = os.path.join(str(app_data_dir()), "photos")
# Preview only: whole image scaled to fit (never cropped). Files on disk are byte-for-byte copies.
PREVIEW_MAX = (320, 320)
DATE_PATTERN_DDMMYYYY = re.compile(r"^(\d{1,2})-(\d{1,2})-(\d{4})$")


def ensure_photos_dir() -> None:
    os.makedirs(PHOTOS_DIR, exist_ok=True)


def parse_optional_date(text: str) -> date | None:
    t = (text or "").strip()
    if not t:
        return None
    m = DATE_PATTERN_DDMMYYYY.match(t)
    if not m:
        raise ValueError("Join date must be DD-MM-YYYY or empty.")
    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        return date(y, mo, d)
    except ValueError as e:
        raise ValueError("Invalid calendar date (DD-MM-YYYY).") from e


def format_join_display(iso_val: str | None) -> str:
    if not iso_val:
        return ""
    try:
        return date.fromisoformat(iso_val).strftime("%d-%m-%Y")
    except ValueError:
        return iso_val


def _parse_entry_to_calendar_date(entry: ttk.Entry) -> date | None:
    t = entry.get().strip()
    if not t:
        return None
    try:
        return parse_optional_date(t)
    except ValueError:
        return None


def copy_photo_to_store(src: str) -> str:
    """Copy the image file as-is (no re-encode, no crop)."""
    ensure_photos_dir()
    ext = os.path.splitext(src)[1]
    if not ext:
        ext = ".jpg"
    dest = os.path.join(PHOTOS_DIR, f"{uuid.uuid4().hex}{ext}")
    shutil.copy2(src, dest)
    return dest


def _safe_delete_stored_photo(path: str | None) -> None:
    if not path or not os.path.isfile(path):
        return
    try:
        common = os.path.commonpath([os.path.realpath(PHOTOS_DIR), os.path.realpath(path)])
    except ValueError:
        return
    if common != os.path.realpath(PHOTOS_DIR):
        return
    try:
        os.remove(path)
    except OSError:
        pass


class LuwangFitnessApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Luwang Fitness — Member Registration")
        self.minsize(1000, 600)
        self.geometry("1100x700")

        self._photo_preview_ref: Any = None
        self._row_thumbs: dict[str, Any] = {}
        self._staged_new_photo: str | None = None
        self._remove_photo_flag: bool = False
        self._editing_id: int | None = None
        self._current_db_photo: str | None = None
        self._logo_image_ref: Any = None
        self._inline_cal: Calendar | None = None
        self._show_inline_cal = tk.BooleanVar(value=False)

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

        logo_frame = ttk.LabelFrame(brand, text="Luwang Fitness", padding=8)
        logo_frame.grid(row=0, column=0, rowspan=2, sticky="ns")
        self._logo_label = tk.Label(logo_frame, bg="#f2f2f2")
        self._logo_label.pack()
        self._load_brand_logo()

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
        self._form_frame = ttk.LabelFrame(left, text="New member", padding=10)
        self._form_frame.pack(fill=tk.BOTH, expand=True)
        form = self._form_frame

        r = 0
        ttk.Label(form, text="Photo (optional)").grid(row=r, column=0, sticky="nw", pady=2)
        photo_row = ttk.Frame(form)
        photo_row.grid(row=r, column=1, sticky="ew", pady=2)
        ttk.Button(photo_row, text="Attach photo…", command=self._pick_photo).pack(side=tk.LEFT)
        ttk.Button(photo_row, text="Clear", command=self._clear_photo).pack(side=tk.LEFT, padx=(8, 0))
        r += 1

        ttk.Label(
            form,
            text="Stored copy is the original file. Preview scales to fit (not cropped).",
            foreground="gray",
            font=("Segoe UI", 8),
        ).grid(row=r, column=1, sticky="w")
        r += 1

        self._preview = tk.Label(form, text="(no image)", bg="#ebebeb", relief=tk.GROOVE)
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

        ttk.Label(form, text="Join date (optional)").grid(row=r, column=0, sticky="ne", pady=2)
        jd = ttk.Frame(form)
        jd.grid(row=r, column=1, sticky="nw", pady=2)
        self._join_date = ttk.Entry(jd, width=14)
        self._join_date.pack(side=tk.LEFT)
        ttk.Button(jd, text="Calendar…", command=self._open_calendar_popup).pack(
            side=tk.LEFT, padx=(6, 0)
        )
        ttk.Label(jd, text="DD-MM-YYYY", foreground="gray").pack(side=tk.LEFT, padx=(8, 0))
        r += 1

        ttk.Checkbutton(
            form,
            text="Show quick calendar (scroll wheel / header arrows change month)",
            variable=self._show_inline_cal,
            command=self._toggle_inline_calendar,
        ).grid(row=r, column=1, sticky="w", pady=(0, 4))
        r += 1

        self._cal_outer = ttk.Frame(form)
        self._cal_outer.grid(row=r, column=1, sticky="w", pady=(0, 4))
        r += 1

        btn_row = ttk.Frame(form)
        btn_row.grid(row=r, column=0, columnspan=2, pady=12, sticky="ew")
        ttk.Button(btn_row, text="Load selected for edit", command=self._load_selected_into_form).pack(
            side=tk.LEFT
        )
        ttk.Button(btn_row, text="New member", command=self._cancel_edit_mode).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        ttk.Button(btn_row, text="Delete selected", command=self._delete_selected).pack(
            side=tk.RIGHT
        )
        self._btn_save = ttk.Button(btn_row, text="Add member", command=self._save_member)
        self._btn_save.pack(side=tk.RIGHT, padx=(0, 8))

        form.columnconfigure(1, weight=1)
        self._update_form_title()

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
        self._tree.heading("join_date", text="Join date (DD-MM-YYYY)")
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

        self._tree.bind("<Double-1>", lambda e: self._load_selected_into_form())

    def _update_form_title(self) -> None:
        if self._editing_id is None:
            self._form_frame.configure(text="New member")
            self._btn_save.configure(text="Add member")
        else:
            self._form_frame.configure(
                text=f"Editing #{self._editing_id} — click New member before adding another person"
            )
            self._btn_save.configure(text="Update member")

    def _refresh_photo_preview(self) -> None:
        if self._remove_photo_flag:
            self._photo_preview_ref = None
            self._preview.configure(image="", text="(no image)")
            return
        path: str | None = None
        if self._staged_new_photo and os.path.isfile(self._staged_new_photo):
            path = self._staged_new_photo
        elif (
            self._editing_id is not None
            and self._current_db_photo
            and os.path.isfile(self._current_db_photo)
        ):
            path = self._current_db_photo
        if path:
            self._show_preview(path)
        else:
            self._photo_preview_ref = None
            self._preview.configure(image="", text="(no image)")

    def _clear_form_fields(self) -> None:
        """Clear the form and leave \"new member\" mode (not editing an existing row)."""
        self._editing_id = None
        self._current_db_photo = None
        self._name.delete(0, tk.END)
        self._member_id.delete(0, tk.END)
        self._address.delete("1.0", tk.END)
        self._join_date.delete(0, tk.END)
        self._staged_new_photo = None
        self._remove_photo_flag = False
        self._update_form_title()
        self._refresh_photo_preview()

    def _cancel_edit_mode(self) -> None:
        self._clear_form_fields()

    def _load_selected_into_form(self) -> None:
        sel = self._tree.selection()
        if not sel:
            messagebox.showinfo("Edit", "Select a row in the table first.")
            return
        row = db.get_member(int(sel[0]))
        if not row:
            messagebox.showerror("Edit", "Member not found.")
            return
        self._editing_id = int(row["id"])
        self._name.delete(0, tk.END)
        self._name.insert(0, row["name"] or "")
        self._member_id.delete(0, tk.END)
        self._member_id.insert(0, row["member_id"] or "")
        self._address.delete("1.0", tk.END)
        if row.get("address"):
            self._address.insert("1.0", row["address"])
        self._join_date.delete(0, tk.END)
        self._join_date.insert(0, format_join_display(row.get("join_date")))
        self._current_db_photo = row.get("photo_path")
        self._staged_new_photo = None
        self._remove_photo_flag = False
        self._refresh_photo_preview()
        self._update_form_title()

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
        self._staged_new_photo = path
        self._remove_photo_flag = False
        self._refresh_photo_preview()

    def _show_preview(self, path: str) -> None:
        try:
            img = Image.open(path)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA")
            disp = ImageOps.contain(img, PREVIEW_MAX, Image.Resampling.LANCZOS)
            if disp.mode == "RGBA":
                rgb = Image.new("RGB", disp.size, (235, 235, 235))
                rgb.paste(disp, mask=disp.split()[3])
                disp = rgb
            self._photo_preview_ref = ImageTk.PhotoImage(disp)
            self._preview.configure(image=self._photo_preview_ref, text="")
        except OSError as e:
            messagebox.showerror("Image error", f"Could not open image:\n{e}")
            if self._staged_new_photo == path:
                self._staged_new_photo = None
            self._photo_preview_ref = None
            self._preview.configure(image="", text="(invalid image)")

    def _clear_photo(self) -> None:
        self._staged_new_photo = None
        self._remove_photo_flag = True
        self._refresh_photo_preview()

    def _load_brand_logo(self) -> None:
        for p in logo_image_paths():
            path = str(p)
            if not os.path.isfile(path):
                continue
            try:
                src = Image.open(path).convert("RGBA")
                src.thumbnail((168, 110), Image.Resampling.LANCZOS)
                # Flatten to RGB: RGBA + PhotoImage often shows blank on Windows Tk.
                bg_rgb = (242, 242, 242)
                img = Image.new("RGB", src.size, bg_rgb)
                alpha = src.split()[3] if src.mode == "RGBA" else None
                img.paste(src, mask=alpha)
                self._logo_image_ref = ImageTk.PhotoImage(img)
                # Do not set width/height in "character" units — breaks image display on some Tk builds.
                self._logo_label.configure(image=self._logo_image_ref, text="", bg="#f2f2f2")
                return
            except OSError:
                continue
        self._logo_label.configure(
            image="",
            text="Luwang\nFitness",
            fg="#555555",
            font=("Segoe UI", 12, "bold"),
        )

    def _bind_calendar_mousewheel(self, cal: Calendar) -> None:
        def on_wheel(e: tk.Event) -> None:
            prev = getattr(cal, "_prev_month", None)
            nxt = getattr(cal, "_next_month", None)
            if not callable(prev) or not callable(nxt):
                return
            num = getattr(e, "num", None)
            delta = getattr(e, "delta", 0) or 0
            if num == 4 or delta > 0:
                prev()
            elif num == 5 or delta < 0:
                nxt()

        cal.bind("<MouseWheel>", on_wheel)
        cal.bind("<Button-4>", on_wheel)
        cal.bind("<Button-5>", on_wheel)

    def _toggle_inline_calendar(self) -> None:
        for w in self._cal_outer.winfo_children():
            w.destroy()
        self._inline_cal = None
        if not self._show_inline_cal.get():
            return
        today = date.today()
        cur = _parse_entry_to_calendar_date(self._join_date) or today
        cal = Calendar(
            self._cal_outer,
            selectmode="day",
            year=cur.year,
            month=cur.month,
            day=cur.day,
            date_pattern="dd-mm-yyyy",
        )
        cal.pack(anchor="w")
        cal.bind("<<CalendarSelected>>", self._on_inline_cal_select)
        self._bind_calendar_mousewheel(cal)
        self._inline_cal = cal

    def _on_inline_cal_select(self, _evt: tk.Event | None = None) -> None:
        if not self._inline_cal:
            return
        try:
            d = self._inline_cal.selection_get()
        except tk.TclError:
            return
        self._join_date.delete(0, tk.END)
        self._join_date.insert(0, d.strftime("%d-%m-%Y"))

    def _open_calendar_popup(self) -> None:
        top = tk.Toplevel(self)
        top.title("Pick join date")
        top.transient(self)
        top.grab_set()
        today = date.today()
        cur = _parse_entry_to_calendar_date(self._join_date) or today
        cal = Calendar(
            top,
            selectmode="day",
            year=cur.year,
            month=cur.month,
            day=cur.day,
            date_pattern="dd-mm-yyyy",
        )
        cal.pack(padx=10, pady=10)
        self._bind_calendar_mousewheel(cal)

        def apply() -> None:
            try:
                d = cal.selection_get()
            except tk.TclError:
                messagebox.showwarning("Date", "Select a day in the calendar.", parent=top)
                return
            self._join_date.delete(0, tk.END)
            self._join_date.insert(0, d.strftime("%d-%m-%Y"))
            top.destroy()

        bf = ttk.Frame(top)
        bf.pack(pady=(0, 10))
        ttk.Button(bf, text="Apply", command=apply).pack(side=tk.LEFT, padx=4)
        ttk.Button(bf, text="Cancel", command=top.destroy).pack(side=tk.LEFT, padx=4)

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

        if self._editing_id is None:
            stored: str | None = None
            if (
                self._staged_new_photo
                and os.path.isfile(self._staged_new_photo)
                and not self._remove_photo_flag
            ):
                try:
                    stored = copy_photo_to_store(self._staged_new_photo)
                except OSError as e:
                    messagebox.showerror("File error", f"Could not save photo:\n{e}")
                    return
            try:
                db.add_member(name, member_id, address, jd, stored)
            except Exception as e:
                err = str(e).lower()
                if "unique" in err:
                    messagebox.showerror(
                        "Duplicate", f"Member ID '{member_id}' is already registered."
                    )
                else:
                    messagebox.showerror("Database error", str(e))
                _safe_delete_stored_photo(stored)
                return
            self._clear_form_fields()
            self._refresh_table()
            messagebox.showinfo("Saved", "Member saved successfully.")
            return

        old_photo = self._current_db_photo
        copied_new: str | None = None
        if self._remove_photo_flag:
            final_photo: str | None = None
        elif self._staged_new_photo and os.path.isfile(self._staged_new_photo):
            try:
                copied_new = copy_photo_to_store(self._staged_new_photo)
            except OSError as e:
                messagebox.showerror("File error", f"Could not save photo:\n{e}")
                return
            final_photo = copied_new
        else:
            final_photo = old_photo

        try:
            db.update_member(self._editing_id, name, member_id, address, jd, final_photo)
        except Exception as e:
            err = str(e).lower()
            if "unique" in err:
                messagebox.showerror(
                    "Duplicate",
                    f"Member ID '{member_id}' is already used by another member.",
                )
            else:
                messagebox.showerror("Database error", str(e))
            _safe_delete_stored_photo(copied_new)
            return

        if self._remove_photo_flag and old_photo:
            _safe_delete_stored_photo(old_photo)
        elif copied_new and old_photo and old_photo != copied_new:
            _safe_delete_stored_photo(old_photo)

        self._current_db_photo = final_photo
        self._staged_new_photo = None
        self._remove_photo_flag = False
        self._refresh_photo_preview()
        self._refresh_table()
        messagebox.showinfo("Saved", "Member updated.")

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
                            format_join_display(row.get("join_date")),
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
                            format_join_display(row.get("join_date")),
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
                        format_join_display(row.get("join_date")),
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
        pk = int(iid)
        if not messagebox.askyesno("Confirm", "Delete this member from the database?"):
            return
        if self._editing_id == pk:
            self._cancel_edit_mode()
        row = db.get_member(pk)
        if row and row.get("photo_path"):
            _safe_delete_stored_photo(row["photo_path"])
        db.delete_member(pk)
        self._refresh_table()


def main() -> None:
    app = LuwangFitnessApp()
    app.mainloop()


if __name__ == "__main__":
    main()
