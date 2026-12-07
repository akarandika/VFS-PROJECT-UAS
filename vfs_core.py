import json
import math
import os
import shlex
from datetime import datetime

BLOCK_SIZE = 16
TOTAL_BLOCKS = 256


class VFSError(Exception):
    pass


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Node:
    is_dir = False

    def __init__(self, name, parent=None):
        self.name = name
        self.parent = parent
        self.created = now()
        self.modified = now()

    def path(self):
        parts = []
        node = self
        while node.parent is not None:
            parts.append(node.name)
            node = node.parent
        return "/" + "/".join(reversed(parts))


class File(Node):
    def __init__(self, name, parent=None, content=""):
        super().__init__(name, parent)
        self.content = content
        self.blocks = []

    @property
    def size(self):
        return len(self.content.encode("utf-8"))


class Directory(Node):
    is_dir = True

    def __init__(self, name, parent=None):
        super().__init__(name, parent)
        self.children = {}

    @property
    def size(self):
        return sum(c.size for c in self.children.values())


class Disk:

    def __init__(self, total_blocks=TOTAL_BLOCKS, block_size=BLOCK_SIZE):
        self.total_blocks = total_blocks
        self.block_size = block_size
        self.bitmap = [False] * total_blocks

    def blocks_needed(self, size):
        return math.ceil(size / self.block_size)

    def allocate(self, n):
        free = [i for i, used in enumerate(self.bitmap) if not used]
        if n > len(free):
            raise VFSError(f"Disk penuh: butuh {n} blok, sisa {len(free)}")
        chosen = free[:n]
        self.reserve(chosen)
        return chosen

    def reserve(self, blocks):
        for i in blocks:
            self.bitmap[i] = True

    def release(self, blocks):
        for i in blocks:
            self.bitmap[i] = False

    @property
    def used(self):
        return sum(self.bitmap)

    @property
    def free(self):
        return self.total_blocks - self.used


class VFS:
    def __init__(self, total_blocks=TOTAL_BLOCKS, block_size=BLOCK_SIZE):
        self.disk = Disk(total_blocks, block_size)
        self.root = Directory("/")
        self.cwd = self.root

    @staticmethod
    def _check_name(name):
        if not name or name in (".", "..") or "/" in name:
            raise VFSError(f"Nama tidak valid: '{name}'")

    def resolve(self, path):
        if not path:
            raise VFSError("Path kosong")
        node = self.root if path.startswith("/") else self.cwd
        for part in path.split("/"):
            if part in ("", "."):
                continue
            if part == "..":
                if node.parent is not None:
                    node = node.parent
                continue
            if not node.is_dir:
                raise VFSError(f"'{node.name}' bukan direktori")
            if part not in node.children:
                raise VFSError(f"'{path}' tidak ditemukan")
            node = node.children[part]
        return node

    def _split(self, path):
        path = path.rstrip("/")
        if "/" in path:
            parent_path, name = path.rsplit("/", 1)
            parent_path = parent_path or "/"
        else:
            parent_path, name = ".", path
        self._check_name(name)
        parent = self.resolve(parent_path)
        if not parent.is_dir:
            raise VFSError(f"'{parent_path}' bukan direktori")
        return parent, name

    def _target(self, node, dst):
        try:
            d = self.resolve(dst)
        except VFSError:
            d = None
        if d is not None and d.is_dir:
            return d, node.name
        return self._split(dst)

    @staticmethod
    def _is_inside(candidate, ancestor):
        n = candidate
        while n is not None:
            if n is ancestor:
                return True
            n = n.parent
        return False

    def walk(self, node=None):
        if node is None:
            node = self.root
        yield node
        if node.is_dir:
            for c in list(node.children.values()):
                yield from self.walk(c)

    def mkdir(self, path):
        parent, name = self._split(path)
        if name in parent.children:
            raise VFSError(f"'{name}' sudah ada")
        d = Directory(name, parent)
        parent.children[name] = d
        parent.modified = now()
        return d

    def touch(self, path):
        parent, name = self._split(path)
        if name in parent.children:
            node = parent.children[name]
            node.modified = now()
            return node
        f = File(name, parent)
        parent.children[name] = f
        parent.modified = now()
        return f

    def _set_content(self, f, content):
        needed = self.disk.blocks_needed(len(content.encode("utf-8")))
        old = f.blocks
        self.disk.release(old)
        try:
            new = self.disk.allocate(needed)
        except VFSError:
            self.disk.reserve(old)
            raise
        f.blocks = new
        f.content = content
        f.modified = now()

    def write_file(self, path, content, append=False):
        parent, name = self._split(path)
        node = parent.children.get(name)
        created = node is None
        if created:
            node = File(name, parent)
        elif node.is_dir:
            raise VFSError(f"'{name}' adalah direktori")
        self._set_content(node, node.content + content if append else content)
        if created:
            parent.children[name] = node
            parent.modified = now()
        return node

    def read_file(self, path):
        node = self.resolve(path)
        if node.is_dir:
            raise VFSError(f"'{node.name}' adalah direktori")
        return node.content

    def list_dir(self, path="."):
        node = self.resolve(path)
        if not node.is_dir:
            return [node]
        return sorted(node.children.values(),
                      key=lambda n: (not n.is_dir, n.name.lower()))

    def cd(self, path):
        node = self.resolve(path)
        if not node.is_dir:
            raise VFSError(f"'{node.name}' bukan direktori")
        self.cwd = node

    def _free(self, node):
        if node.is_dir:
            for c in node.children.values():
                self._free(c)
        else:
            self.disk.release(node.blocks)
            node.blocks = []

    def remove(self, path, recursive=False):
        node = self.resolve(path)
        if node is self.root:
            raise VFSError("Root tidak boleh dihapus")
        if node.is_dir and node.children and not recursive:
            raise VFSError(f"Direktori '{node.name}' tidak kosong (pakai rm -r)")
        if self._is_inside(self.cwd, node):
            self.cwd = node.parent
        self._free(node)
        del node.parent.children[node.name]
        node.parent.modified = now()

    def rename(self, path, new_name):
        node = self.resolve(path)
        if node is self.root:
            raise VFSError("Root tidak bisa di-rename")
        self._check_name(new_name)
        parent = node.parent
        if new_name == node.name:
            return
        if new_name in parent.children:
            raise VFSError(f"'{new_name}' sudah ada")
        del parent.children[node.name]
        node.name = new_name
        parent.children[new_name] = node
        node.modified = now()
        parent.modified = now()

    def move(self, src, dst):
        node = self.resolve(src)
        if node is self.root:
            raise VFSError("Root tidak bisa dipindah")
        parent, name = self._target(node, dst)
        existing = parent.children.get(name)
        if existing is node:
            return
        if existing is not None:
            raise VFSError(f"'{name}' sudah ada di tujuan")
        if node.is_dir and self._is_inside(parent, node):
            raise VFSError("Tidak bisa memindah direktori ke dalam dirinya sendiri")
        old_parent = node.parent
        del old_parent.children[node.name]
        old_parent.modified = now()
        node.name = name
        node.parent = parent
        parent.children[name] = node
        parent.modified = now()

    def _clone(self, node, parent, name, allocated):
        if node.is_dir:
            d = Directory(name, parent)
            for cname, c in node.children.items():
                d.children[cname] = self._clone(c, d, cname, allocated)
            return d
        f = File(name, parent)
        self._set_content(f, node.content)
        allocated.append(f)
        return f

    def copy(self, src, dst):
        node = self.resolve(src)
        if node is self.root:
            raise VFSError("Root tidak bisa disalin")
        parent, name = self._target(node, dst)
        if name in parent.children:
            raise VFSError(f"'{name}' sudah ada di tujuan")
        if node.is_dir and self._is_inside(parent, node):
            raise VFSError("Tidak bisa menyalin direktori ke dalam dirinya sendiri")
        allocated = []
        try:
            clone = self._clone(node, parent, name, allocated)
        except VFSError:
            for f in allocated:
                self.disk.release(f.blocks)
            raise
        parent.children[name] = clone
        parent.modified = now()

    def find(self, keyword):
        kw = keyword.lower()
        return [n.path() for n in self.walk()
                if n is not self.root and kw in n.name.lower()]

    def tree_lines(self, node=None, prefix=""):
        if node is None:
            node = self.root
        lines = []
        items = sorted(node.children.values(),
                       key=lambda n: (not n.is_dir, n.name.lower()))
        for i, c in enumerate(items):
            last = i == len(items) - 1
            lines.append(prefix + ("└── " if last else "├── ")
                         + c.name + ("/" if c.is_dir else ""))
            if c.is_dir:
                lines.extend(self.tree_lines(c, prefix + ("    " if last else "│   ")))
        return lines

    def disk_info(self):
        d = self.disk
        return {"total": d.total_blocks, "used": d.used, "free": d.free,
                "block_size": d.block_size,
                "percent": 100 * d.used / d.total_blocks}

    def owner_map(self):
        owners = {}
        for n in self.walk():
            if not n.is_dir:
                for b in n.blocks:
                    owners[b] = n.path()
        return owners

    def _to_dict(self, node):
        d = {"type": "dir" if node.is_dir else "file", "name": node.name,
             "created": node.created, "modified": node.modified}
        if node.is_dir:
            d["children"] = [self._to_dict(c) for c in node.children.values()]
        else:
            d["content"] = node.content
        return d

    def save(self, filename):
        data = {"block_size": self.disk.block_size,
                "total_blocks": self.disk.total_blocks,
                "root": self._to_dict(self.root)}
        try:
            tmp_name = filename + ".tmp"
            with open(tmp_name, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(tmp_name, filename)
        except OSError as e:
            raise VFSError(f"Gagal menyimpan: {e}")

    def _build(self, parent, items):
        for it in items:
            self._check_name(it["name"])
            if it["type"] == "dir":
                node = Directory(it["name"], parent)
                parent.children[node.name] = node
                self._build(node, it.get("children", []))
            else:
                node = File(it["name"], parent)
                self._set_content(node, it.get("content", ""))
                parent.children[node.name] = node
            node.created = it.get("created", node.created)
            node.modified = it.get("modified", node.modified)

    def load(self, filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                data = json.load(f)
            tmp = VFS(data["total_blocks"], data["block_size"])
            tmp._build(tmp.root, data["root"].get("children", []))
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise VFSError(f"Gagal memuat file: {e}")
        self.disk, self.root, self.cwd = tmp.disk, tmp.root, tmp.root


HELP = """Perintah yang tersedia:
  pwd                     tampilkan direktori aktif
  ls [-l] [path]          daftar isi direktori
  cd [path]               pindah direktori (tanpa argumen = root)
  mkdir <path>...         buat direktori
  touch <path>...         buat file kosong / perbarui waktu
  cat <path>              tampilkan isi file
  write <path> <teks>     tulis (timpa) isi file; \\n = baris baru
  append <path> <teks>    tambah isi file
  rm [-r] <path>...       hapus file / direktori (-r = rekursif)
  mv <src> <dst>          pindah / ganti nama
  cp <src> <dst>          salin (direktori ikut seluruh isinya)
  rename <path> <nama>    ganti nama
  find <kata>             cari berdasarkan nama
  stat <path>             detail file/direktori
  tree                    tampilkan pohon direktori
  df                      pemakaian disk
  clear                   bersihkan layar terminal
Tips: nama berspasi ditulis dengan tanda kutip, contoh: mkdir "folder baru" """


def _need(args, minimum, usage, exact=False):
    if len(args) < minimum or (exact and len(args) != minimum):
        raise VFSError(f"Pemakaian: {usage}")


def _fmt(node, long):
    name = node.name + ("/" if node.is_dir else "")
    if long:
        return f"{'d' if node.is_dir else '-'} {node.size:>6}  {node.modified}  {name}"
    return name


def _stat(node):
    lines = [f"Nama     : {node.name}",
             f"Path     : {node.path()}",
             f"Tipe     : {'Direktori' if node.is_dir else 'File'}",
             f"Ukuran   : {node.size} byte",
             f"Dibuat   : {node.created}",
             f"Diubah   : {node.modified}"]
    if node.is_dir:
        lines.append(f"Isi      : {len(node.children)} item")
    else:
        lines.append(f"Blok disk: {node.blocks if node.blocks else '-'}")
    return "\n".join(lines)


def _dispatch(vfs, cmd, args):
    if cmd == "help":
        return HELP
    if cmd == "pwd":
        return vfs.cwd.path()
    if cmd == "ls":
        long = "-l" in args
        paths = [a for a in args if a != "-l"] or ["."]
        out = []
        for p in paths:
            if len(paths) > 1:
                out.append(f"{p}:")
            out.extend(_fmt(n, long) for n in vfs.list_dir(p))
        return "\n".join(out) if out else "(kosong)"
    if cmd == "cd":
        vfs.cd(args[0] if args else "/")
        return ""
    if cmd == "mkdir":
        _need(args, 1, "mkdir <path>...")
        for a in args:
            vfs.mkdir(a)
        return ""
    if cmd == "touch":
        _need(args, 1, "touch <path>...")
        for a in args:
            vfs.touch(a)
        return ""
    if cmd == "cat":
        _need(args, 1, "cat <path>")
        return "\n".join(vfs.read_file(a) for a in args)
    if cmd in ("write", "append"):
        _need(args, 2, f"{cmd} <path> <teks>")
        text = " ".join(args[1:]).replace("\\n", "\n")
        vfs.write_file(args[0], text, append=(cmd == "append"))
        return ""
    if cmd == "rm":
        recursive = "-r" in args
        paths = [a for a in args if a != "-r"]
        _need(paths, 1, "rm [-r] <path>...")
        for p in paths:
            vfs.remove(p, recursive)
        return ""
    if cmd == "mv":
        _need(args, 2, "mv <src> <dst>", exact=True)
        vfs.move(args[0], args[1])
        return ""
    if cmd == "cp":
        _need(args, 2, "cp <src> <dst>", exact=True)
        vfs.copy(args[0], args[1])
        return ""
    if cmd == "rename":
        _need(args, 2, "rename <path> <nama baru>", exact=True)
        vfs.rename(args[0], args[1])
        return ""
    if cmd == "find":
        _need(args, 1, "find <kata>", exact=True)
        return "\n".join(vfs.find(args[0])) or "(tidak ditemukan)"
    if cmd == "stat":
        _need(args, 1, "stat <path>", exact=True)
        return _stat(vfs.resolve(args[0]))
    if cmd == "tree":
        return "\n".join(["/"] + vfs.tree_lines())
    if cmd == "df":
        i = vfs.disk_info()
        return (f"Blok terpakai : {i['used']}/{i['total']} ({i['percent']:.1f}%)\n"
                f"Blok kosong   : {i['free']}\n"
                f"Ukuran blok   : {i['block_size']} byte\n"
                f"Kapasitas     : {i['total'] * i['block_size']} byte")
    return f"Perintah tidak dikenal: {cmd} (ketik 'help')"


def run_command(vfs, line):
    try:
        parts = shlex.split(line)
    except ValueError as e:
        return f"Error: {e}"
    if not parts:
        return ""
    try:
        return _dispatch(vfs, parts[0].lower(), parts[1:])
    except VFSError as e:
        return f"Error: {e}"
