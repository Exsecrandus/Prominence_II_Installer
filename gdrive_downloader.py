import re
from pathlib import Path
from typing import Callable, Optional

import requests

from config import EXPECTED_ARCHIVE_MB, GDRIVE_FILE_ID

DEFAULT_EXPECTED_BYTES = int(EXPECTED_ARCHIVE_MB * 1024 * 1024)


def download_from_gdrive(
    dest_path: Path,
    file_id: str = GDRIVE_FILE_ID,
    on_progress: Optional[Callable[[int, int], None]] = None,
    is_cancelled: Optional[Callable[[], bool]] = None,
) -> Path:
    session = requests.Session()
    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
    })

    base_url = f"https://drive.google.com/uc?export=download&id={file_id}"
    resp = session.get(base_url, stream=True, timeout=30)
    resp.raise_for_status()

    content_type = resp.headers.get("Content-Type", "").lower()
    if "text/html" in content_type:
        html = resp.text
        resp.close()

        lower_html = html.lower()
        if "quota exceeded" in lower_html or "too many users have viewed or downloaded" in lower_html:
            raise RuntimeError(
                "Превышен лимит скачиваний на Google Drive. Используйте зеркало Proton Drive или локальный архив."
            )

        action_match = re.search(r'action="([^"]+)"', html)
        action_url = action_match.group(1) if action_match else "https://drive.usercontent.google.com/download"

        params = {}
        for tag in re.findall(r"<input\b[^>]*>", html, flags=re.IGNORECASE):
            type_match = re.search(r'\btype="([^"]*)"', tag, flags=re.IGNORECASE)
            if not type_match or type_match.group(1).lower() != "hidden":
                continue
            name_match = re.search(r'\bname="([^"]+)"', tag, flags=re.IGNORECASE)
            if not name_match:
                continue
            value_match = re.search(r'\bvalue="([^"]*)"', tag, flags=re.IGNORECASE)
            params[name_match.group(1)] = value_match.group(1) if value_match else ""

        if "id" not in params:
            params["id"] = file_id
        if "export" not in params:
            params["export"] = "download"
        if "confirm" not in params:
            params["confirm"] = "t"

        resp = session.get(action_url, params=params, stream=True, timeout=30)
        resp.raise_for_status()

        if "text/html" in resp.headers.get("Content-Type", "").lower():
            resp.close()
            raise RuntimeError(
                "Google Drive заблокировал прямое скачивание (возможно, лимит квоты). Попробуйте Proton Drive."
            )

    total_bytes = int(resp.headers.get("Content-Length", 0) or 0)
    if total_bytes <= 0:
        total_bytes = DEFAULT_EXPECTED_BYTES

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = dest_path.with_suffix(".part")
    received = 0

    try:
        with open(part_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=262144):
                if is_cancelled and is_cancelled():
                    raise RuntimeError("Установка отменена пользователем.")
                if chunk:
                    f.write(chunk)
                    received += len(chunk)
                    if on_progress:
                        on_progress(received, total_bytes)
    except Exception:
        part_path.unlink(missing_ok=True)
        raise
    finally:
        resp.close()

    if received < 1024 * 1024:
        part_path.unlink(missing_ok=True)
        raise RuntimeError("Скачанный файл повреждён или слишком мал.")

    if dest_path.exists():
        dest_path.unlink()
    part_path.rename(dest_path)
    return dest_path
