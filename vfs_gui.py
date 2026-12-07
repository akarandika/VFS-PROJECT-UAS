import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog

from vfs_core import VFS, VFSError, run_command

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vfs_data.json")

BG = "#f4f5f7"
PANEL = "#ffffff"
LINE = "#e2e5ea"
TEXT = "#1f2933"
MUTED = "#7b8794"
ACCENT = "#2f6fed"
ACCENT_SOFT = "#e5eeff"
FREE = "#e3e6eb"
PALETTE = ["#2f6fed", "#f59f00", "#e03131", "#12b886",
           "#7048e8", "#e64980", "#1098ad", "#74b816"]


def fmt_size(n):
    if n < 1024:
        return f"{n} B"
    return f"{n / 1024:.1f} KB"


def join(folder, name):
    return "/" + name if folder == "/" else folder + "/" + name


class VFSApp:
    def __init__(self, root):
        self.root = root
        root.title("VFS Simulator")
        root.geometry("1120x700")
        root.minsize(900, 560)
        root.configure(bg=BG)

        self.vfs = VFS()
        self.clipboard = None
        self.current_file = None
        self.rows = {}
        self.owners = {}
        self.busy = False
        self.term_visible = False
        self.startup_warning = None

        self.load_or_seed()
        self.setup_style()
        self.make_icons()
        self.build_menu()
        self.build_ui()
        self.refresh()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        if self.startup_warning:
            root.after(200, self.show_startup_warning)

    def seed_demo(self):
        v = self.vfs
        v.mkdir("/Dokumen")
        v.mkdir("/Dokumen/Tugas")
        v.mkdir("/Gambar")
        v.write_file("/Dokumen/catatan.txt", "Halo, ini VFS Simulator!\nCoba edit file ini.")
        v.write_file("/Dokumen/Tugas/sistem_berkas.txt", "Tugas Sistem Berkas pertemuan 13.")
        v.write_file("/Gambar/info.txt", "Folder ini masih kosong.")
        v.cwd = v.root

    def load_or_seed(self):
        if os.path.exists(DATA_FILE):
            try:
                self.vfs.load(DATA_FILE)
                return
            except VFSError as e:
                backup = DATA_FILE + ".bak"
                try:
                    os.replace(DATA_FILE, backup)
                except OSError:
                    pass
                self.startup_warning = (f"{e}\n\nFile lama diamankan sebagai:\n{backup}\n"
                                        "Aplikasi dimulai dengan data contoh.")
        self.seed_demo()

    def show_startup_warning(self):
        messagebox.showwarning("Data tersimpan tidak bisa dimuat",
                               self.startup_warning, parent=self.root)

    def autosave(self):
        try:
            self.vfs.save(DATA_FILE)
        except VFSError as e:
            self.clip_var.set(f"PERINGATAN: gagal simpan otomatis ({e})")

    def on_close(self):
        self.autosave()
        self.root.destroy()

    def setup_style(self):
        st = ttk.Style(self.root)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure(".", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        st.configure("TFrame", background=BG)
        st.configure("Card.TFrame", background=PANEL)
        st.configure("TLabel", background=BG, foreground=TEXT)
        st.configure("Card.TLabel", background=PANEL)
        st.configure("Muted.TLabel", background=BG, foreground=MUTED)
        st.configure("CardMuted.TLabel", background=PANEL, foreground=MUTED)
        st.configure("Title.TLabel", background=PANEL, font=("Segoe UI", 14, "bold"))
        st.configure("TEntry", fieldbackground=PANEL, bordercolor=LINE,
                     lightcolor=LINE, darkcolor=LINE, padding=4)
        st.configure("Tool.TButton", background=PANEL, bordercolor=LINE, lightcolor=PANEL,
                     darkcolor=PANEL, focuscolor=PANEL, padding=(12, 6), relief="flat")
        st.map("Tool.TButton", background=[("active", ACCENT_SOFT), ("disabled", BG)])
        st.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                     bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT,
                     focuscolor=ACCENT, padding=(12, 6), relief="flat")
        st.map("Accent.TButton", background=[("active", "#1f5bd1"), ("disabled", "#a9c3f7")],
               foreground=[("disabled", "#ffffff")])
        st.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                     rowheight=28, borderwidth=0)
        st.map("Treeview", background=[("selected", ACCENT_SOFT)],
               foreground=[("selected", TEXT)])
        st.configure("Treeview.Heading", background=BG, foreground=MUTED, relief="flat",
                     font=("Segoe UI", 9, "bold"), padding=(8, 6))
        st.map("Treeview.Heading", background=[("active", BG)])
        st.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    def make_icons(self):
        folder = tk.PhotoImage(width=18, height=16)
        folder.put("#d99a00", to=(1, 2, 8, 5))
        folder.put("#f5b82e", to=(1, 4, 17, 14))
        folder.put("#ffd466", to=(1, 6, 17, 7))
        file = tk.PhotoImage(width=18, height=16)
        file.put("#9aa5b1", to=(4, 1, 14, 15))
        file.put("#ffffff", to=(5, 2, 13, 14))
        for y in (5, 8, 11):
            file.put("#c5ccd4", to=(7, y, 12, y + 1))
        drive = tk.PhotoImage(width=18, height=16)
        drive.put("#2f6fed", to=(1, 3, 17, 13))
        drive.put("#7ea6f7", to=(3, 5, 15, 6))
        drive.put("#ffffff", to=(13, 10, 15, 11))
        self.icon_dir = folder
        self.icon_file = file
        self.icon_root = drive

    def build_menu(self):
        bar = tk.Menu(self.root)
        menu = tk.Menu(bar, tearoff=0)
        menu.add_command(label="Ekspor ke JSON...", command=self.export_json)
        menu.add_command(label="Impor dari JSON...", command=self.import_json)
        menu.add_separator()
        menu.add_command(label="Keluar", command=self.on_close)
        bar.add_cascade(label="Berkas", menu=menu)
        self.root.config(menu=bar)

    def build_ui(self):
        root = self.root
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        head = ttk.Frame(root, padding=(12, 10, 12, 4))
        head.grid(row=0, column=0, sticky="ew")
        head.columnconfigure(2, weight=1)
        ttk.Button(head, text="↑", width=3, style="Tool.TButton",
                   command=self.go_up).grid(row=0, column=0)
        ttk.Button(head, text="⌂", width=3, style="Tool.TButton",
                   command=self.go_root).grid(row=0, column=1, padx=4)
        self.path_var = tk.StringVar()
        path_entry = ttk.Entry(head, textvariable=self.path_var)
        path_entry.grid(row=0, column=2, sticky="ew", padx=4, ipady=3)
        path_entry.bind("<Return>", self.go_path)
        ttk.Label(head, text="Cari", style="Muted.TLabel").grid(row=0, column=3, padx=(12, 4))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.on_search())
        ttk.Entry(head, textvariable=self.search_var, width=22).grid(row=0, column=4, ipady=3)

        bar = ttk.Frame(root, padding=(12, 4, 12, 8))
        bar.grid(row=1, column=0, sticky="ew")
        actions = [("+ Folder", self.new_folder, "Accent.TButton"),
                   ("+ File", self.new_file, "Tool.TButton"),
                   ("Potong", self.cut, "Tool.TButton"),
                   ("Salin", self.copy, "Tool.TButton"),
                   ("Tempel", self.paste, "Tool.TButton"),
                   ("Rename", self.rename, "Tool.TButton"),
                   ("Hapus", self.delete, "Tool.TButton")]
        for text, cmd, style in actions:
            ttk.Button(bar, text=text, style=style, command=cmd).pack(side="left", padx=(0, 6))
        self.clip_var = tk.StringVar()
        ttk.Label(bar, textvariable=self.clip_var, style="Muted.TLabel").pack(side="right")

        body = ttk.PanedWindow(root, orient="horizontal")
        body.grid(row=2, column=0, sticky="nsew", padx=12)

        side_box = ttk.Frame(body, style="Card.TFrame")
        self.side = ttk.Treeview(side_box, show="tree", selectmode="browse")
        self.side.column("#0", width=210)
        side_scroll = ttk.Scrollbar(side_box, orient="vertical", command=self.side.yview)
        self.side.configure(yscrollcommand=side_scroll.set)
        self.side.pack(side="left", fill="both", expand=True)
        side_scroll.pack(side="right", fill="y")
        self.side.bind("<ButtonRelease-1>", self.on_side_click)
        body.add(side_box, weight=1)

        list_box = ttk.Frame(body, style="Card.TFrame")
        self.listing = ttk.Treeview(list_box, columns=("type", "size", "modified"),
                                    show="tree headings", selectmode="browse")
        self.listing.heading("#0", text="Nama", anchor="w")
        self.listing.heading("type", text="Jenis", anchor="w")
        self.listing.heading("size", text="Ukuran", anchor="e")
        self.listing.heading("modified", text="Diubah", anchor="w")
        self.listing.column("#0", width=240, stretch=True)
        self.listing.column("type", width=70, stretch=False)
        self.listing.column("size", width=80, anchor="e", stretch=False)
        self.listing.column("modified", width=150, stretch=False)
        list_scroll = ttk.Scrollbar(list_box, orient="vertical", command=self.listing.yview)
        self.listing.configure(yscrollcommand=list_scroll.set)
        self.listing.pack(side="left", fill="both", expand=True)
        list_scroll.pack(side="right", fill="y")
        self.empty = ttk.Label(list_box, text="Folder ini kosong", style="CardMuted.TLabel")
        self.listing.bind("<<TreeviewSelect>>", self.on_list_select)
        self.listing.bind("<Double-1>", self.on_list_open)
        self.listing.bind("<Return>", lambda e: self.open_selected())
        self.listing.bind("<BackSpace>", lambda e: self.go_up())
        self.listing.bind("<Delete>", lambda e: self.delete())
        self.listing.bind("<F2>", lambda e: self.rename())
        self.listing.bind("<Control-x>", lambda e: self.cut())
        self.listing.bind("<Control-c>", lambda e: self.copy())
        self.listing.bind("<Control-v>", lambda e: self.paste())
        for seq in ("<Button-3>", "<Button-2>", "<Control-Button-1>"):
            self.listing.bind(seq, self.show_menu)
        body.add(list_box, weight=3)

        self.menu = tk.Menu(root, tearoff=0)
        for item in [("Buka", self.open_selected), ("Potong", self.cut),
                     ("Salin", self.copy), ("Tempel", self.paste), None,
                     ("Rename", self.rename), ("Hapus", self.delete)]:
            if item is None:
                self.menu.add_separator()
            else:
                self.menu.add_command(label=item[0], command=item[1])

        detail = ttk.Frame(body, style="Card.TFrame", padding=14)
        self.title_var = tk.StringVar()
        ttk.Label(detail, textvariable=self.title_var, style="Title.TLabel").pack(anchor="w")
        info = ttk.Frame(detail, style="Card.TFrame")
        info.pack(fill="x", pady=(8, 10))
        self.meta = []
        for r in range(6):
            key, value = tk.StringVar(), tk.StringVar()
            ttk.Label(info, textvariable=key, style="CardMuted.TLabel").grid(
                row=r, column=0, sticky="nw", padx=(0, 12), pady=1)
            ttk.Label(info, textvariable=value, style="Card.TLabel", wraplength=230,
                      justify="left").grid(row=r, column=1, sticky="w", pady=1)
            self.meta.append((key, value))
        self.editor = tk.Text(detail, wrap="word", undo=True, relief="flat", bd=0,
                              bg="#fafbfc", fg=TEXT, highlightthickness=1,
                              highlightbackground=LINE, highlightcolor=ACCENT,
                              padx=10, pady=8, height=8, state="disabled",
                              font=("Consolas", 10))
        self.editor.pack(fill="both", expand=True)
        self.editor.bind("<Control-s>", lambda e: self.save_content() or "break")
        self.save_btn = ttk.Button(detail, text="Simpan isi file", style="Accent.TButton",
                                   command=self.save_content, state="disabled")
        self.save_btn.pack(anchor="e", pady=(10, 0))
        body.add(detail, weight=2)

        self.term = ttk.Frame(root, padding=(12, 8, 12, 0))
        self.term.grid(row=3, column=0, sticky="ew")
        self.term.columnconfigure(1, weight=1)
        self.out = tk.Text(self.term, height=9, bg="#1b1f27", fg="#d7dde8", relief="flat",
                           bd=0, padx=10, pady=8, state="disabled", wrap="word",
                           font=("Consolas", 10))
        self.out.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.prompt_var = tk.StringVar()
        ttk.Label(self.term, textvariable=self.prompt_var, style="Muted.TLabel").grid(
            row=1, column=0, sticky="w", pady=(6, 0))
        self.cmd_var = tk.StringVar()
        self.term_entry = ttk.Entry(self.term, textvariable=self.cmd_var)
        self.term_entry.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(6, 0), ipady=3)
        self.term_entry.bind("<Return>", self.on_command)
        self.term.grid_remove()
        self.print_out("Terminal VFS. Ketik 'help' untuk daftar perintah.")

        status = ttk.Frame(root, padding=(12, 8, 12, 10))
        status.grid(row=4, column=0, sticky="ew")
        status.columnconfigure(1, weight=1)
        self.term_btn = ttk.Button(status, text="Terminal", style="Tool.TButton",
                                   command=self.toggle_terminal)
        self.term_btn.grid(row=0, column=0, padx=(0, 12))
        self.strip = tk.Canvas(status, height=12, bg=BG, highlightthickness=0)
        self.strip.grid(row=0, column=1, sticky="ew")
        self.strip.bind("<Configure>", lambda e: self.draw_disk())
        self.strip.bind("<Motion>", self.on_strip_move)
        self.disk_var = tk.StringVar()
        ttk.Label(status, textvariable=self.disk_var, style="Muted.TLabel").grid(
            row=0, column=2, padx=(12, 0))
        self.hover_var = tk.StringVar()
        ttk.Label(status, textvariable=self.hover_var, style="Muted.TLabel").grid(
            row=1, column=1, sticky="w", pady=(4, 0))

    def open_side_paths(self):
        found = set()

        def walk(iid):
            for child in self.side.get_children(iid):
                if self.root.tk.getboolean(self.side.item(child, "open")):
                    found.add(child)
                walk(child)
        walk("")
        return found

    def fill_side(self, node, opened):
        folders = sorted((c for c in node.children.values() if c.is_dir),
                         key=lambda n: n.name.lower())
        for c in folders:
            p = c.path()
            self.side.insert(node.path(), "end", iid=p, text=" " + c.name,
                             image=self.icon_dir, open=p in opened)
            self.fill_side(c, opened)

    def refresh_side(self):
        opened = self.open_side_paths()
        node = self.vfs.cwd
        while node.parent is not None:
            node = node.parent
            opened.add(node.path())
        kids = self.side.get_children()
        if kids:
            self.side.delete(*kids)
        self.side.insert("", "end", iid="/", text=" Root", image=self.icon_root, open=True)
        self.fill_side(self.vfs.root, opened)
        target = self.vfs.cwd.path()
        self.side.selection_set(target)
        self.side.see(target)

    def selected(self):
        sel = self.listing.selection()
        if not sel:
            return None
        return self.vfs.cwd.children.get(self.rows.get(sel[0]))

    def refresh_list(self, select=None):
        if select is None:
            current = self.selected()
            select = current.name if current else None
        kids = self.listing.get_children()
        if kids:
            self.listing.delete(*kids)
        self.rows = {}
        keyword = self.search_var.get().strip().lower()
        items = [n for n in self.vfs.list_dir(".") if keyword in n.name.lower()]
        chosen = None
        for i, n in enumerate(items):
            iid = f"r{i}"
            self.rows[iid] = n.name
            self.listing.insert("", "end", iid=iid, text=" " + n.name,
                                image=self.icon_dir if n.is_dir else self.icon_file,
                                values=("Folder" if n.is_dir else "File",
                                        fmt_size(n.size), n.modified))
            if n.name == select:
                chosen = iid
        if chosen:
            self.listing.selection_set(chosen)
            self.listing.see(chosen)
        if items:
            self.empty.place_forget()
        else:
            self.empty.place(relx=0.5, rely=0.5, anchor="center")
        self.show_detail(self.selected())

    def show_detail(self, node):
        is_file = node is not None and not node.is_dir
        self.current_file = node if is_file else None
        shown = node if node is not None else self.vfs.cwd
        self.title_var.set("Root" if shown is self.vfs.root else shown.name)
        rows = [("Lokasi", shown.path()),
                ("Jenis", "Folder" if shown.is_dir else "File"),
                ("Ukuran", fmt_size(shown.size)),
                ("Dibuat", shown.created),
                ("Diubah", shown.modified)]
        if shown.is_dir:
            rows.append(("Isi", f"{len(shown.children)} item"))
        else:
            rows.append(("Blok", ", ".join(map(str, shown.blocks)) or "-"))
        for (key, value), (k, v) in zip(self.meta, rows):
            key.set(k)
            value.set(v)
        self.editor.config(state="normal")
        self.editor.delete("1.0", "end")
        if is_file:
            self.editor.insert("1.0", shown.content)
            self.editor.edit_reset()
        else:
            self.editor.config(state="disabled")
        self.save_btn.config(state="normal" if is_file else "disabled")

    def update_header(self):
        path = self.vfs.cwd.path()
        self.path_var.set(path)
        self.prompt_var.set(f"{path} $")

    def draw_disk(self):
        canvas = self.strip
        canvas.delete("all")
        self.owners = self.vfs.owner_map()
        total = self.vfs.disk.total_blocks
        cell = max(canvas.winfo_width(), 1) / total
        for b in range(total):
            owner = self.owners.get(b)
            color = FREE if owner is None else PALETTE[sum(map(ord, owner)) % len(PALETTE)]
            canvas.create_rectangle(b * cell, 0, (b + 1) * cell, 12, fill=color, outline="")
        info = self.vfs.disk_info()
        self.disk_var.set(f"{info['used']}/{info['total']} blok terpakai "
                          f"({info['percent']:.0f}%)")

    def on_strip_move(self, event):
        total = self.vfs.disk.total_blocks
        b = int(event.x / max(self.strip.winfo_width(), 1) * total)
        if 0 <= b < total:
            self.hover_var.set(f"Blok {b}: {self.owners.get(b) or 'kosong'}")

    def refresh(self, select=None):
        self.busy = True
        try:
            self.refresh_side()
            self.refresh_list(select)
            self.update_header()
            self.draw_disk()
        finally:
            self.busy = False
        self.autosave()

    def on_search(self):
        if not self.busy:
            self.refresh_list()

    def navigate(self, path, select=None):
        try:
            self.vfs.cd(path)
        except VFSError as e:
            messagebox.showerror("Error", str(e), parent=self.root)
            self.update_header()
            return False
        self.busy = True
        self.search_var.set("")
        self.busy = False
        self.refresh(select)
        return True

    def go_up(self):
        parent = self.vfs.cwd.parent
        if parent is not None:
            self.navigate(parent.path(), select=self.vfs.cwd.name)

    def go_root(self):
        self.navigate("/")

    def go_path(self, _event=None):
        self.navigate(self.path_var.get().strip() or "/")

    def on_side_click(self, event):
        if "indicator" in self.side.identify_element(event.x, event.y):
            return
        iid = self.side.identify_row(event.y)
        if iid and iid != self.vfs.cwd.path():
            self.navigate(iid)

    def on_list_select(self, _event=None):
        self.show_detail(self.selected())

    def on_list_open(self, event):
        iid = self.listing.identify_row(event.y)
        if iid:
            self.listing.selection_set(iid)
            self.open_selected()

    def open_selected(self):
        node = self.selected()
        if node is None:
            return
        if node.is_dir:
            self.navigate(node.path())
        else:
            self.editor.focus_set()

    def show_menu(self, event):
        iid = self.listing.identify_row(event.y)
        if iid:
            self.listing.selection_set(iid)
        else:
            self.listing.selection_remove(*self.listing.selection())
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def run(self, func, *args, select=None):
        try:
            func(*args)
        except VFSError as e:
            messagebox.showerror("Error", str(e), parent=self.root)
            return False
        self.refresh(select)
        return True

    def new_folder(self):
        name = simpledialog.askstring("Folder Baru", "Nama folder:", parent=self.root)
        if name:
            self.run(self.vfs.mkdir, join(self.vfs.cwd.path(), name), select=name)

    def new_file(self):
        name = simpledialog.askstring("File Baru", "Nama file:", parent=self.root)
        if name:
            self.run(self.vfs.touch, join(self.vfs.cwd.path(), name), select=name)

    def rename(self):
        node = self.selected()
        if node is None:
            messagebox.showinfo("Rename", "Pilih file atau folder dulu.", parent=self.root)
            return
        new = simpledialog.askstring("Rename", "Nama baru:", initialvalue=node.name,
                                     parent=self.root)
        if new:
            self.run(self.vfs.rename, node.path(), new, select=new)

    def delete(self):
        node = self.selected()
        if node is None:
            messagebox.showinfo("Hapus", "Pilih file atau folder dulu.", parent=self.root)
            return
        extra = " beserta seluruh isinya" if node.is_dir and node.children else ""
        if messagebox.askyesno("Hapus", f"Hapus '{node.name}'{extra}?", parent=self.root):
            self.run(self.vfs.remove, node.path(), True)

    def set_clipboard(self, mode):
        node = self.selected()
        if node is None:
            messagebox.showinfo("Clipboard", "Pilih file atau folder dulu.", parent=self.root)
            return
        self.clipboard = (node.path(), mode)
        label = "Dipotong" if mode == "cut" else "Disalin"
        self.clip_var.set(f"{label}: {node.path()}")

    def cut(self):
        self.set_clipboard("cut")

    def copy(self):
        self.set_clipboard("copy")

    def clear_clipboard(self):
        self.clipboard = None
        self.clip_var.set("")

    @staticmethod
    def unique_name(folder, name):
        if name not in folder.children:
            return name
        if "." in name[1:]:
            stem, ext = name.rsplit(".", 1)
            ext = "." + ext
        else:
            stem, ext = name, ""
        candidate, n = f"{stem} (salinan){ext}", 2
        while candidate in folder.children:
            candidate, n = f"{stem} (salinan {n}){ext}", n + 1
        return candidate

    def paste(self):
        if self.clipboard is None:
            messagebox.showinfo("Tempel", "Clipboard kosong. Pilih item lalu Potong atau Salin.",
                                parent=self.root)
            return
        src, mode = self.clipboard
        folder = self.vfs.cwd
        try:
            node = self.vfs.resolve(src)
        except VFSError:
            self.clear_clipboard()
            messagebox.showerror("Tempel", "Item sumber sudah tidak ada.", parent=self.root)
            return
        if mode == "cut":
            if self.run(self.vfs.move, src, folder.path(), select=node.name):
                self.clear_clipboard()
        else:
            name = self.unique_name(folder, node.name)
            dst = folder.path() if name == node.name else join(folder.path(), name)
            self.run(self.vfs.copy, src, dst, select=name)

    def save_content(self):
        node = self.current_file
        if node is None:
            return
        text = self.editor.get("1.0", "end-1c")
        self.run(self.vfs.write_file, node.path(), text, select=node.name)

    def export_json(self):
        filename = filedialog.asksaveasfilename(defaultextension=".json",
                                                filetypes=[("JSON", "*.json")],
                                                parent=self.root)
        if filename:
            try:
                self.vfs.save(filename)
                messagebox.showinfo("Ekspor", f"Tersimpan ke:\n{filename}", parent=self.root)
            except VFSError as e:
                messagebox.showerror("Error", str(e), parent=self.root)

    def import_json(self):
        filename = filedialog.askopenfilename(filetypes=[("JSON", "*.json")],
                                              parent=self.root)
        if filename:
            self.run(self.vfs.load, filename, select=None)

    def toggle_terminal(self):
        if self.term_visible:
            self.term.grid_remove()
        else:
            self.term.grid()
            self.term_entry.focus_set()
        self.term_visible = not self.term_visible
        self.term_btn.config(text="Tutup Terminal" if self.term_visible else "Terminal")

    def print_out(self, text):
        self.out.config(state="normal")
        self.out.insert("end", text + "\n")
        self.out.see("end")
        self.out.config(state="disabled")

    def on_command(self, _event=None):
        line = self.cmd_var.get().strip()
        self.cmd_var.set("")
        if not line:
            return
        self.print_out(f"{self.vfs.cwd.path()} $ {line}")
        if line == "clear":
            self.out.config(state="normal")
            self.out.delete("1.0", "end")
            self.out.config(state="disabled")
            return
        output = run_command(self.vfs, line)
        if output:
            self.print_out(output)
        self.refresh()


def main():
    root = tk.Tk()
    VFSApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
