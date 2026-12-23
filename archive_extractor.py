import datetime
import re
import shutil
import subprocess
import zipfile
from pathlib import Path
from typing import Callable, Optional

from config import BASE_DIR


def backup_old_mods(dest: Path) -> Optional[Path]:
    old_mods = dest / "mods"
    if old_mods.exists() and any(old_mods.iterdir()):
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = dest / f"mods_backup_{stamp}"
        old_mods.rename(backup_dir)
        return backup_dir
    return None


def _find_rar_tool() -> tuple[str, str]:
    bundled_unrar = BASE_DIR / "bin" / "UnRAR.exe"
    if bundled_unrar.exists():
        return "unrar", str(bundled_unrar)

    candidates = [
        ("7z", r"C:\Program Files\7-Zip\7z.exe"),
        ("7z", r"C:\Program Files (x86)\7-Zip\7z.exe"),
        ("unrar", r"C:\Program Files\WinRAR\UnRAR.exe"),
        ("winrar", r"C:\Program Files\WinRAR\WinRAR.exe"),
    ]
    for kind, p in candidates:
        if Path(p).exists():
            return kind, p
    for exe in ("7z", "unrar", "tar"):
        found = shutil.which(exe)
        if found:
            return exe, found
    raise RuntimeError("Не найден распаковщик .rar (UnRAR.exe / 7-Zip / WinRAR).")


def _find_7z_tool() -> str:
    candidates = [
        r"C:\Program Files\7-Zip\7z.exe",
        r"C:\Program Files (x86)\7-Zip\7z.exe",
    ]
    for p in candidates:
        if Path(p).exists():
            return p
    found = shutil.which("7z")
    if found:
        return found
    raise RuntimeError("Для распаковки .7z требуется установленный 7-Zip.")


def extract_archive(
    archive_path: Path,
    dest: Path,
    temp_dir: Path,
    on_progress: Optional[Callable[[int, str], None]] = None,
    is_cancelled: Optional[Callable[[], bool]] = None,
):
    dest.mkdir(parents=True, exist_ok=True)
    with open(archive_path, "rb") as f:
        magic = f.read(8)

    if magic.startswith(b"PK"):
        _extract_zip(archive_path, dest, on_progress, is_cancelled)
    elif magic.startswith(b"Rar!") or archive_path.suffix.lower() == ".rar":
        _extract_rar(archive_path, dest, temp_dir, on_progress, is_cancelled)
    elif magic.startswith(b"7z\xbc\xaf'\x1c") or archive_path.suffix.lower() == ".7z":
        _extract_external(archive_path, dest, temp_dir, "7z", _find_7z_tool(), on_progress, is_cancelled)
    else:
        _extract_zip(archive_path, dest, on_progress, is_cancelled)


def _extract_zip(
    zip_path: Path,
    dest: Path,
    on_progress: Optional[Callable[[int, str], None]],
    is_cancelled: Optional[Callable[[], bool]],
):
    with zipfile.ZipFile(zip_path, "r") as zf:
        members = zf.infolist()
        total = len(members)
        if total == 0:
            raise RuntimeError("Архив пуст.")

        top_dirs = {m.filename.split("/")[0] for m in members if "/" in m.filename}
        strip_prefix = ""
        if len(top_dirs) == 1:
            candidate = next(iter(top_dirs))
            if any(
                m.filename.startswith(f"{candidate}/mods/") or m.filename.startswith(f"{candidate}/config/")
                for m in members
            ):
                strip_prefix = f"{candidate}/"

        for idx, member in enumerate(members, 1):
            if is_cancelled and is_cancelled():
                raise RuntimeError("Установка отменена пользователем.")
            rel = member.filename
            if strip_prefix and rel.startswith(strip_prefix):
                rel = rel[len(strip_prefix):]
            if not rel or rel.endswith("/"):
                continue
            if rel.startswith("saves/") and (dest / rel).exists():
                continue

            out_path = dest / rel
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, open(out_path, "wb") as dst:
                shutil.copyfileobj(src, dst)

            if on_progress and (idx % 50 == 0 or idx == total):
                pct = int((idx / total) * 100)
                on_progress(pct, f"Распаковка файлов: {idx} / {total}...")


def _extract_rar(
    rar_path: Path,
    dest: Path,
    temp_dir: Path,
    on_progress: Optional[Callable[[int, str], None]],
    is_cancelled: Optional[Callable[[], bool]],
):
    kind, tool = _find_rar_tool()
    _extract_external(rar_path, dest, temp_dir, kind, tool, on_progress, is_cancelled)


def _extract_external(
    archive_path: Path,
    dest: Path,
    temp_dir: Path,
    kind: str,
    tool: str,
    on_progress: Optional[Callable[[int, str], None]],
    is_cancelled: Optional[Callable[[], bool]],
):
    extract_tmp = temp_dir / "extracted"
    if extract_tmp.exists():
        shutil.rmtree(extract_tmp, ignore_errors=True)
    extract_tmp.mkdir(parents=True, exist_ok=True)

    if kind == "7z":
        cmd = [tool, "x", str(archive_path), f"-o{extract_tmp}", "-y", "-bsp1"]
    elif kind in ("unrar", "winrar"):
        cmd = [tool, "x", "-o+", "-y", str(archive_path), str(extract_tmp) + "\\"]
    else:
        cmd = [tool, "-xf", str(archive_path), "-C", str(extract_tmp)]

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    buf = b""
    last_rar_pct = -1
    label = archive_path.suffix.lower() or "архива"
    while True:
        if is_cancelled and is_cancelled():
            proc.kill()
            raise RuntimeError("Установка отменена пользователем.")
        chunk = proc.stdout.read(64)
        if not chunk:
            break
        buf += chunk
        matches = re.findall(rb"(\d{1,3})%", buf)
        if matches:
            rar_pct = min(100, int(matches[-1]))
            if rar_pct != last_rar_pct:
                last_rar_pct = rar_pct
                if on_progress:
                    on_progress(int(rar_pct * 0.7), f"Распаковка архива ({label}): {rar_pct}%")
            buf = buf[-32:]

    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"Ошибка распаковки {label} (код {ret}).")

    src_root = extract_tmp
    entries = list(extract_tmp.iterdir())
    if len(entries) == 1 and entries[0].is_dir():
        if (entries[0] / "mods").exists() or (entries[0] / "config").exists():
            src_root = entries[0]

    all_files = [item for item in src_root.rglob("*") if item.is_file()]
    total_files = len(all_files)
    if on_progress:
        on_progress(70, f"Копирование файлов сборки (0 / {total_files})...")

    for idx, item in enumerate(all_files, 1):
        if is_cancelled and is_cancelled():
            raise RuntimeError("Установка отменена пользователем.")
        rel = item.relative_to(src_root)
        if rel.parts and rel.parts[0].lower() == "saves" and (dest / rel).exists():
            continue
        target_file = dest / rel
        target_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target_file)

        if on_progress and (idx % 50 == 0 or idx == total_files):
            pct = 70 + int((idx / max(1, total_files)) * 30)
            on_progress(pct, f"Копирование файлов: {idx} / {total_files}...")
