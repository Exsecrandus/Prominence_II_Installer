import os
import shutil
import sys
import time
from pathlib import Path
from typing import Callable, Optional

from config import BASE_DIR, EXPECTED_ARCHIVE_MB, PROTON_URL

DEFAULT_EXPECTED_BYTES = int(EXPECTED_ARCHIVE_MB * 1024 * 1024)


def download_from_proton(
    temp_dir: Path,
    url: str = PROTON_URL,
    on_status: Optional[Callable[[str], None]] = None,
    on_progress: Optional[Callable[[int, int], None]] = None,
    is_cancelled: Optional[Callable[[], bool]] = None,
) -> Path:
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

    import playwright._impl._driver as pw_driver
    import playwright._impl.transport as pw_transport
    from playwright.sync_api import sync_playwright

    need_fallback = False
    try:
        node_exe, cli_js = pw_driver.compute_driver_executable()
        if not Path(node_exe).exists() or not Path(cli_js).exists():
            need_fallback = True
    except Exception:
        need_fallback = True

    if need_fallback:
        driver_dir = BASE_DIR / "playwright" / "driver"
        alt_node = driver_dir / "node.exe"
        alt_cli = driver_dir / "package" / "cli.js"
        if alt_node.exists() and alt_cli.exists():
            pair = (str(alt_node), str(alt_cli))
            pw_driver.compute_driver_executable = lambda: pair
            if hasattr(pw_transport, "compute_driver_executable"):
                pw_transport.compute_driver_executable = lambda: pair

    dl_dir = temp_dir / "proton_dl"
    dl_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = None
        for channel in ("msedge", "chrome", None):
            try:
                kwargs = {"headless": True, "downloads_path": str(dl_dir)}
                if channel:
                    kwargs["channel"] = channel
                browser = p.chromium.launch(**kwargs)
                break
            except Exception:
                continue

        if browser is None:
            raise RuntimeError("Не найден Microsoft Edge или Google Chrome для скачивания с Proton Drive.")

        try:
            context = browser.new_context(accept_downloads=True, locale="ru-RU")
            page = context.new_page()
            completed_downloads = []
            page.on("download", lambda d: completed_downloads.append(d))

            if on_status:
                on_status("Подключение к Proton Drive...")
            page.goto(url, wait_until="domcontentloaded", timeout=60000)

            btns = page.locator("button:has-text('Скачать'), button:has-text('Download')")
            btns.first.wait_for(state="visible", timeout=45000)
            if btns.count() >= 2:
                btns.nth(1).click()
            else:
                btns.first.click()

            if on_status:
                on_status("Proton Drive: запуск загрузки...")

            last_size = -1
            stable_ticks = 0
            started = False
            start_wait = time.monotonic()
            while not (is_cancelled and is_cancelled()):
                page.wait_for_timeout(800)

                partials = list(dl_dir.glob("*.crdownload")) + list(dl_dir.glob("*.tmp"))
                if partials:
                    started = True
                    sz = partials[0].stat().st_size
                    if on_progress:
                        on_progress(sz, DEFAULT_EXPECTED_BYTES)
                    last_size = sz
                    stable_ticks = 0
                    continue

                finished = [f for f in dl_dir.iterdir() if f.is_file()]
                if finished:
                    started = True
                    f = finished[0]
                    sz = f.stat().st_size
                    if sz > 1024 * 1024:
                        if sz == last_size:
                            stable_ticks += 1
                        else:
                            last_size = sz
                            stable_ticks = 0
                        if on_progress:
                            on_progress(sz, DEFAULT_EXPECTED_BYTES)
                        if stable_ticks >= 2:
                            if completed_downloads and completed_downloads[0].suggested_filename:
                                dest = temp_dir / completed_downloads[0].suggested_filename
                                shutil.move(str(f), str(dest))
                                return dest
                            return f

                if not started and (time.monotonic() - start_wait) > 60:
                    raise RuntimeError(
                        "Proton Drive не начал загрузку в течение 60 секунд. Попробуйте Google Drive или локальный архив."
                    )

            raise RuntimeError("Установка отменена пользователем.")
        finally:
            try:
                browser.close()
            except Exception:
                pass
