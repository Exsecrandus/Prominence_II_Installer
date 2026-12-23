import shutil
import tempfile
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QThread, Signal

from archive_extractor import backup_old_mods, extract_archive
from gdrive_downloader import download_from_gdrive
from proton_downloader import download_from_proton
from runtime_manager import (
    configure_curseforge_instance,
    configure_options_txt,
    configure_prism_instance,
    ensure_java_17,
    install_fabric_and_profile,
    is_curseforge,
    is_prism_or_multimc,
)


class InstallerWorker(QThread):
    progress = Signal(int)
    status = Signal(str)
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        target_dir: Path,
        mirror: str,
        local_zip: Optional[Path],
        install_fabric: bool = True,
        enable_ru: bool = True,
    ):
        super().__init__()
        self.target_dir = target_dir
        self.mirror = mirror
        self.local_zip = local_zip
        self.install_fabric = install_fabric
        self.enable_ru = enable_ru
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def _is_cancelled(self) -> bool:
        return self._cancelled

    def run(self):
        temp_dir: Optional[Path] = None
        try:
            temp_dir = Path(tempfile.mkdtemp(prefix="prominence_ru_"))
            archive_path = self.local_zip

            if self.mirror == "gdrive":
                self.status.emit("Подключение к Google Drive...")
                self.progress.emit(1)
                archive_path = temp_dir / "Prominence_II_RU.archive"

                def on_gd_prog(recv: int, total: int):
                    pct = min(44, max(1, int((recv / max(1, total)) * 45)))
                    self.progress.emit(pct)
                    self.status.emit(
                        f"Скачивание с Google Drive: {recv / (1024*1024):.1f} / {total / (1024*1024):.1f} МБ"
                    )

                download_from_gdrive(
                    archive_path,
                    on_progress=on_gd_prog,
                    is_cancelled=self._is_cancelled,
                )
                self.progress.emit(45)

            elif self.mirror == "proton":
                self.status.emit("Подключение к Proton Drive...")
                self.progress.emit(1)

                def on_pr_prog(recv: int, total: int):
                    pct = min(44, max(2, int((recv / max(1, total)) * 45)))
                    self.progress.emit(pct)
                    self.status.emit(f"Скачивание с Proton Drive: {recv / (1024*1024):.1f} МБ...")

                archive_path = download_from_proton(
                    temp_dir,
                    on_status=self.status.emit,
                    on_progress=on_pr_prog,
                    is_cancelled=self._is_cancelled,
                )
                self.progress.emit(45)

            elif self.mirror == "local":
                if not archive_path or not archive_path.exists():
                    raise RuntimeError("Локальный архив не выбран или не существует.")
                self.progress.emit(45)

            if self._cancelled:
                raise RuntimeError("Установка отменена пользователем.")

            backup_old_mods(self.target_dir)
            self.status.emit("Распаковка файлов сборки...")

            def on_ext_prog(sub_pct: int, msg: str):
                overall = 45 + int((sub_pct / 100.0) * 35)
                self.progress.emit(min(80, overall))
                self.status.emit(msg)

            extract_archive(
                archive_path,
                self.target_dir,
                temp_dir,
                on_progress=on_ext_prog,
                is_cancelled=self._is_cancelled,
            )
            self.progress.emit(80)

            if self._cancelled:
                raise RuntimeError("Установка отменена пользователем.")

            def on_java_prog(sub_pct: int, msg: str):
                overall = 80 + int((sub_pct / 100.0) * 8)
                self.progress.emit(min(88, overall))
                self.status.emit(msg)

            java17_path = ensure_java_17(
                temp_dir,
                on_progress=on_java_prog,
                is_cancelled=self._is_cancelled,
            )
            self.progress.emit(88)

            if self._cancelled:
                raise RuntimeError("Установка отменена пользователем.")

            if is_prism_or_multimc(self.target_dir):
                self.status.emit("Настройка профиля Prism / MultiMC...")
                configure_prism_instance(self.target_dir, java17_path)
            elif is_curseforge(self.target_dir):
                self.status.emit("Настройка профиля CurseForge...")
                configure_curseforge_instance(self.target_dir)
            elif self.install_fabric:
                self.status.emit("Установка ядра Fabric Loader 1.20.1...")
                install_fabric_and_profile(temp_dir, self.target_dir, java17_path)
            self.progress.emit(95)

            if self.enable_ru:
                self.status.emit("Настройка русификатора и оптимизации...")
                configure_options_txt(self.target_dir)

            self.progress.emit(100)
            self.status.emit("Установка успешно завершена!")
            self.finished_ok.emit(
                f"Сборка Prominence II: Hasturian Era (RU) установлена в:\n{self.target_dir}"
            )
        except Exception as exc:
            import traceback
            tb = traceback.extract_tb(exc.__traceback__)
            loc = f" ({Path(tb[-1].filename).name}:{tb[-1].lineno})" if tb else ""
            self.failed.emit(f"{exc}{loc}")
        finally:
            if temp_dir and temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)
