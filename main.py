import shutil
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QIcon, QPalette, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from config import ICON_PATH
from installer_worker import InstallerWorker
from launcher_detector import LauncherInfo, detect_launchers
from runtime_manager import find_java_17

STYLESHEET = """
QFrame#Toast {
    background-color: #0F241D;
    border: 1px solid #10B981;
    border-radius: 12px;
}
QMainWindow {
    background-color: #0A0C10;
}
QWidget {
    color: #E6EDF3;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QFrame#Sidebar {
    background-color: #0E1117;
    border-right: 1px solid #1C212D;
}
QFrame#Card {
    background-color: #131720;
    border: 1px solid #1F2533;
    border-radius: 14px;
}
QFrame#LauncherCard {
    background-color: #161B26;
    border: 1px solid #232A3B;
    border-radius: 12px;
}
QFrame#LauncherCard:hover {
    background-color: #1A202E;
    border: 1px solid #333C52;
}
QFrame#LauncherCard[selected="true"] {
    background-color: #1B1F2C;
    border: 1px solid #F59E0B;
}
QFrame#Footer {
    background-color: #0E1117;
    border-top: 1px solid #1C212D;
}
QLabel#BrandTitle {
    font-size: 20px;
    font-weight: 800;
    color: #F9FAFB;
}
QLabel#BrandBadge {
    background-color: #261C0B;
    color: #FBBF24;
    border: 1px solid #6B440A;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}
QLabel#StepDotPending {
    background-color: #161B26;
    border: 1px solid #2A3244;
    border-radius: 13px;
    color: #8B949E;
    font-size: 11px;
    font-weight: 700;
}
QLabel#StepDotActive {
    background-color: #F59E0B;
    border: 1px solid #FBBF24;
    border-radius: 13px;
    color: #0A0C10;
    font-size: 11px;
    font-weight: 800;
}
QLabel#StepDotDone {
    background-color: #064E3B;
    border: 1px solid #10B981;
    border-radius: 13px;
    color: #34D399;
    font-size: 11px;
    font-weight: 800;
}
QFrame#StepLinePending {
    background-color: #1F2533;
}
QFrame#StepLineDone {
    background-color: #10B981;
}
QFrame#SysBox {
    background-color: #131720;
    border: 1px solid #1F2533;
    border-radius: 12px;
}
QLabel#SectionTitle {
    font-size: 15px;
    font-weight: 700;
    color: #F9FAFB;
}
QLabel#Muted {
    color: #8B949E;
    font-size: 12px;
}
QLabel#BadgeDetected {
    background-color: #063F30;
    color: #34D399;
    border: 1px solid #065F46;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#BadgeMissing {
    background-color: #1B202C;
    color: #8B949E;
    border: 1px solid #262D3D;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 11px;
}
QLineEdit {
    background-color: #0A0C10;
    border: 1px solid #232A3B;
    border-radius: 8px;
    padding: 10px 14px;
    color: #F3F4F6;
}
QLineEdit:focus {
    border-color: #F59E0B;
}
QPushButton {
    background-color: #1C2230;
    border: 1px solid #2B3346;
    border-radius: 8px;
    padding: 9px 16px;
    color: #E6EDF3;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #242B3D;
    border-color: #39435A;
}
QPushButton#PrimaryBtn {
    background-color: #F59E0B;
    border: none;
    color: #0A0C10;
    font-size: 14px;
    font-weight: 800;
    padding: 13px 28px;
    border-radius: 10px;
}
QPushButton#PrimaryBtn:hover {
    background-color: #FBBF24;
}
QPushButton#PrimaryBtn:disabled {
    background-color: #232A3B;
    color: #6E7681;
}
QProgressBar {
    background-color: #0A0C10;
    border: 1px solid #1F2533;
    border-radius: 7px;
    height: 12px;
    text-align: center;
    font-size: 10px;
    color: #F9FAFB;
}
QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #D97706, stop:1 #FBBF24);
    border-radius: 6px;
}
QTextEdit {
    background-color: #080A0E;
    border: 1px solid #1C212D;
    border-radius: 8px;
    padding: 10px;
    font-family: "Consolas", monospace;
    font-size: 12px;
    color: #8B949E;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QFrame#Toast {
    background-color: #0F241D;
    border: 1px solid #10B981;
    border-radius: 12px;
}
"""


class ToastNotification(QFrame):
    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setFixedWidth(360)
        self.hide()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)

        icon = QLabel("✓")
        icon.setFixedSize(28, 28)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(
            "background-color: #064E3B; color: #34D399; border-radius: 14px; font-weight: 800; font-size: 14px;"
        )

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.title_lbl = QLabel("Готово!")
        self.title_lbl.setStyleSheet("color: #ECFDF5; font-weight: 700; font-size: 13px;")
        self.msg_lbl = QLabel("")
        self.msg_lbl.setStyleSheet("color: #A7F3D0; font-size: 11px;")
        self.msg_lbl.setWordWrap(True)
        text_col.addWidget(self.title_lbl)
        text_col.addWidget(self.msg_lbl)

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(24, 24)
        close_btn.setStyleSheet(
            "background: transparent; border: none; color: #6EE7B7; font-weight: 700; padding: 0;"
        )
        close_btn.clicked.connect(self.hide)

        layout.addWidget(icon, 0, Qt.AlignTop)
        layout.addLayout(text_col, 1)
        layout.addWidget(close_btn, 0, Qt.AlignTop)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, title: str, message: str, duration_ms: int = 8000):
        self.title_lbl.setText(title)
        self.msg_lbl.setText(message)
        self.adjustSize()
        self.reposition()
        self.show()
        self.raise_()
        self._timer.start(duration_ms)

    def reposition(self):
        p = self.parentWidget()
        if p:
            x = p.width() - self.width() - 28
            y = p.height() - self.height() - 88
            self.move(max(12, x), max(12, y))


class ProminenceInstallerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Prominence II: Hasturian Era (RU) — Установщик")
        self.setMinimumSize(960, 680)
        self.setStyleSheet(STYLESHEET)

        icon_path = ICON_PATH
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.launchers = detect_launchers()
        self.worker: InstallerWorker | None = None
        self.local_zip_path: Path | None = None

        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(305)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(24, 24, 24, 24)
        sb_layout.setSpacing(14)

        if icon_path.exists():
            logo_lbl = QLabel()
            pix = QPixmap(str(icon_path)).scaled(230, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_lbl.setPixmap(pix)
            logo_lbl.setAlignment(Qt.AlignCenter)
            sb_layout.addWidget(logo_lbl)
        else:
            brand = QLabel("Prominence II\nHasturian Era")
            brand.setObjectName("BrandTitle")
            sb_layout.addWidget(brand)

        badge = QLabel("v4.1.10 • РУССКАЯ ВЕРСИЯ")
        badge.setObjectName("BrandBadge")
        badge.setAlignment(Qt.AlignCenter)
        sb_layout.addWidget(badge)
        sb_layout.addSpacing(8)

        steps_hdr = QLabel("ПРОЦЕСС УСТАНОВКИ")
        steps_hdr.setStyleSheet("color: #6E7681; font-size: 11px; font-weight: 700; letter-spacing: 0.8px;")
        sb_layout.addWidget(steps_hdr)

        steps_data = [
            ("Загрузка сборки", "Архив ~1.5 ГБ"),
            ("Распаковка файлов", "Моды, конфиги, квесты"),
            ("Проверка Java 17", "Автоустановка при отсутствии"),
            ("Настройка ядра", "Fabric 1.20.1 и профиль"),
            ("Финализация", "Русификатор и графика"),
        ]
        self.step_dots: list[QLabel] = []
        self.step_titles: list[QLabel] = []
        self.step_subs: list[QLabel] = []
        self.step_lines: list[QFrame] = []

        stepper_widget = QWidget()
        stepper_layout = QVBoxLayout(stepper_widget)
        stepper_layout.setContentsMargins(0, 4, 0, 4)
        stepper_layout.setSpacing(0)

        for idx, (s_title, s_sub) in enumerate(steps_data):
            row_w = QWidget()
            row_l = QHBoxLayout(row_w)
            row_l.setContentsMargins(0, 0, 0, 0)
            row_l.setSpacing(12)

            left_col = QVBoxLayout()
            left_col.setContentsMargins(0, 0, 0, 0)
            left_col.setSpacing(0)

            dot = QLabel(str(idx + 1))
            dot.setFixedSize(26, 26)
            dot.setAlignment(Qt.AlignCenter)
            dot.setObjectName("StepDotPending")
            left_col.addWidget(dot, 0, Qt.AlignHCenter)

            if idx < len(steps_data) - 1:
                line = QFrame()
                line.setFixedSize(2, 24)
                line.setObjectName("StepLinePending")
                left_col.addWidget(line, 0, Qt.AlignHCenter)
                self.step_lines.append(line)

            text_col = QVBoxLayout()
            text_col.setContentsMargins(0, 2, 0, 0)
            text_col.setSpacing(2)
            t_lbl = QLabel(s_title)
            t_lbl.setStyleSheet("font-weight: 600; color: #C9D1D9; font-size: 13px;")
            sub_lbl = QLabel(s_sub)
            sub_lbl.setStyleSheet("color: #6E7681; font-size: 11px;")
            text_col.addWidget(t_lbl)
            text_col.addWidget(sub_lbl)
            if idx < len(steps_data) - 1:
                text_col.addSpacing(14)

            row_l.addLayout(left_col)
            row_l.addLayout(text_col, 1)
            stepper_layout.addWidget(row_w)

            self.step_dots.append(dot)
            self.step_titles.append(t_lbl)
            self.step_subs.append(sub_lbl)

        sb_layout.addWidget(stepper_widget)
        sb_layout.addStretch()

        sys_box = QFrame()
        sys_box.setObjectName("SysBox")
        sys_l = QVBoxLayout(sys_box)
        sys_l.setContentsMargins(14, 12, 14, 12)
        sys_l.setSpacing(6)

        sys_hdr = QLabel("ПРОВЕРКА СИСТЕМЫ")
        sys_hdr.setStyleSheet("font-weight: 700; color: #6E7681; font-size: 11px; letter-spacing: 0.6px;")
        sys_l.addWidget(sys_hdr)

        has_java17 = find_java_17() is not None
        free_gb = shutil.disk_usage(Path.home()).free / (1024 ** 3)

        java_lbl = QLabel(f"Java 17:  {'Найдена ✓' if has_java17 else 'Не найдена ⚠'}")
        java_lbl.setStyleSheet(f"color: {'#34D399' if has_java17 else '#FBBF24'}; font-size: 12px;")
        ram_lbl = QLabel("Выделение памяти:  8 ГБ ОЗУ (авто)")
        ram_lbl.setStyleSheet("color: #C9D1D9; font-size: 12px;")
        disk_lbl = QLabel(f"На диске:  {free_gb:.1f} ГБ свободно")
        disk_lbl.setStyleSheet(f"color: {'#C9D1D9' if free_gb >= 6 else '#F87171'}; font-size: 12px;")

        sys_l.addWidget(java_lbl)
        sys_l.addWidget(ram_lbl)
        sys_l.addWidget(disk_lbl)
        sb_layout.addWidget(sys_box)

        main_layout.addWidget(sidebar)

        right_col = QWidget()
        right_layout = QVBoxLayout(right_col)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        c_layout = QVBoxLayout(content)
        c_layout.setContentsMargins(32, 28, 32, 24)
        c_layout.setSpacing(20)

        lc_card = QFrame()
        lc_card.setObjectName("Card")
        lc_layout = QVBoxLayout(lc_card)
        lc_layout.setContentsMargins(20, 20, 20, 20)
        lc_layout.setSpacing(14)

        lc_title = QLabel("1. Выберите лаунчер и папку установки")
        lc_title.setObjectName("SectionTitle")
        lc_layout.addWidget(lc_title)

        grid = QGridLayout()
        grid.setSpacing(10)
        self.launcher_group = QButtonGroup(self)
        self.launcher_cards: list[tuple[QFrame, QRadioButton, LauncherInfo]] = []

        default_idx = 0
        for i, info in enumerate(self.launchers):
            card = QFrame()
            card.setObjectName("LauncherCard")
            card_l = QVBoxLayout(card)
            card_l.setContentsMargins(14, 12, 14, 12)
            card_l.setSpacing(4)

            top_row = QHBoxLayout()
            rb = QRadioButton(info.name)
            rb.setStyleSheet("font-weight: 600; color: #F9FAFB;")
            self.launcher_group.addButton(rb, i)

            b = QLabel("Найден" if info.detected else "Не найден")
            b.setObjectName("BadgeDetected" if info.detected else "BadgeMissing")
            top_row.addWidget(rb)
            top_row.addStretch()
            top_row.addWidget(b)

            sub = QLabel(info.subtitle)
            sub.setObjectName("Muted")
            sub.setWordWrap(True)

            card_l.addLayout(top_row)
            card_l.addWidget(sub)
            grid.addWidget(card, i // 2, i % 2)
            self.launcher_cards.append((card, rb, info))

            if info.detected and default_idx == 0:
                default_idx = i

        self.launcher_group.buttonClicked.connect(self._on_launcher_changed)
        lc_layout.addLayout(grid)

        path_row = QHBoxLayout()
        self.path_edit = QLineEdit()
        browse_btn = QPushButton("Обзор...")
        browse_btn.clicked.connect(self._browse_target)
        path_row.addWidget(self.path_edit)
        path_row.addWidget(browse_btn)
        lc_layout.addLayout(path_row)
        c_layout.addWidget(lc_card)

        sc_card = QFrame()
        sc_card.setObjectName("Card")
        sc_layout = QVBoxLayout(sc_card)
        sc_layout.setContentsMargins(20, 20, 20, 20)
        sc_layout.setSpacing(10)

        sc_title = QLabel("2. Источник архива сборки")
        sc_title.setObjectName("SectionTitle")
        sc_layout.addWidget(sc_title)

        self.mirror_group = QButtonGroup(self)
        self.rb_gdrive = QRadioButton("Google Drive (авто)")
        self.rb_proton = QRadioButton("Proton Drive (авто)")
        self.rb_local = QRadioButton("Локальный архив .zip / .rar (уже скачан на ПК)")
        self.rb_gdrive.setChecked(True)

        self.mirror_group.addButton(self.rb_gdrive, 0)
        self.mirror_group.addButton(self.rb_proton, 1)
        self.mirror_group.addButton(self.rb_local, 2)

        local_row = QHBoxLayout()
        local_row.addWidget(self.rb_local)
        self.local_btn = QPushButton("Выбрать архив...")
        self.local_btn.clicked.connect(self._browse_zip)
        local_row.addStretch()
        local_row.addWidget(self.local_btn)

        sc_layout.addWidget(self.rb_gdrive)
        sc_layout.addWidget(self.rb_proton)
        sc_layout.addLayout(local_row)
        c_layout.addWidget(sc_card)
        c_layout.addStretch()

        scroll.setWidget(content)
        right_layout.addWidget(scroll)

        footer = QFrame()
        footer.setObjectName("Footer")
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(32, 16, 32, 16)
        f_layout.setSpacing(16)

        prog_col = QVBoxLayout()
        prog_col.setSpacing(6)
        self.status_label = QLabel("Готово к установке")
        self.status_label.setObjectName("Muted")
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        prog_col.addWidget(self.status_label)
        prog_col.addWidget(self.progress_bar)

        self.install_btn = QPushButton("Установить сборку")
        self.install_btn.setObjectName("PrimaryBtn")
        self.install_btn.clicked.connect(self._start_install)

        f_layout.addLayout(prog_col, 1)
        f_layout.addWidget(self.install_btn)
        right_layout.addWidget(footer)

        main_layout.addWidget(right_col, 1)

        self.launcher_cards[default_idx][1].setChecked(True)
        self._on_launcher_changed()

        self.toast = ToastNotification(self)

    def _on_launcher_changed(self):
        idx = self.launcher_group.checkedId()
        for i, (card, _, info) in enumerate(self.launcher_cards):
            card.setProperty("selected", i == idx)
            card.style().unpolish(card)
            card.style().polish(card)
            if i == idx:
                self.path_edit.setText(str(info.path))

    def _browse_target(self):
        folder = QFileDialog.getExistingDirectory(self, "Выберите папку установки", self.path_edit.text())
        if folder:
            self.path_edit.setText(folder)

    def _browse_zip(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите архив сборки", "", "Archives (*.zip *.rar *.7z)"
        )
        if file_path:
            self.local_zip_path = Path(file_path)
            self.rb_local.setChecked(True)
            self.rb_local.setText(f"Локальный архив: {self.local_zip_path.name}")

    def _start_install(self):
        raw_path = self.path_edit.text().strip()
        if not raw_path:
            QMessageBox.warning(self, "Ошибка", "Укажите папку установки.")
            return
        target = Path(raw_path)

        idx = self.launcher_group.checkedId()
        install_fabric = True
        if 0 <= idx < len(self.launcher_cards):
            install_fabric = self.launcher_cards[idx][2].needs_fabric_core

        self.install_btn.setEnabled(False)
        self._on_progress(0)

        if self.rb_proton.isChecked():
            self._run_worker(target, "proton", None, install_fabric)
        elif self.rb_gdrive.isChecked():
            self._run_worker(target, "gdrive", None, install_fabric)
        else:
            self._run_worker(target, "local", self.local_zip_path, install_fabric)

    def _run_worker(self, target: Path, mirror: str, local_zip: Path | None, install_fabric: bool):
        self.worker = InstallerWorker(
            target_dir=target,
            mirror=mirror,
            local_zip=local_zip,
            install_fabric=install_fabric,
            enable_ru=True,
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.status.connect(self.status_label.setText)
        self.worker.finished_ok.connect(self._on_success)
        self.worker.failed.connect(self._on_error)
        self.worker.start()

    def _on_progress(self, val: int):
        self.progress_bar.setValue(val)
        if val <= 0:
            active_idx = -1
        elif val < 45:
            active_idx = 0
        elif val < 80:
            active_idx = 1
        elif val < 88:
            active_idx = 2
        elif val < 95:
            active_idx = 3
        elif val < 100:
            active_idx = 4
        else:
            active_idx = 5

        for i, dot in enumerate(self.step_dots):
            if i < active_idx:
                dot.setText("✓")
                dot.setObjectName("StepDotDone")
                self.step_titles[i].setStyleSheet("font-weight: 600; color: #34D399; font-size: 13px;")
                self.step_subs[i].setStyleSheet("color: #10B981; font-size: 11px;")
            elif i == active_idx:
                dot.setText(str(i + 1))
                dot.setObjectName("StepDotActive")
                self.step_titles[i].setStyleSheet("font-weight: 700; color: #FBBF24; font-size: 13px;")
                self.step_subs[i].setStyleSheet("color: #D97706; font-size: 11px;")
            else:
                dot.setText(str(i + 1))
                dot.setObjectName("StepDotPending")
                self.step_titles[i].setStyleSheet("font-weight: 600; color: #C9D1D9; font-size: 13px;")
                self.step_subs[i].setStyleSheet("color: #6E7681; font-size: 11px;")

            dot.style().unpolish(dot)
            dot.style().polish(dot)

            if i < len(self.step_lines):
                line = self.step_lines[i]
                line.setObjectName("StepLineDone" if i < active_idx else "StepLinePending")
                line.style().unpolish(line)
                line.style().polish(line)

    def _on_success(self, msg: str):
        self.install_btn.setEnabled(True)
        self.toast.show_message("Установка завершена!", msg)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "toast") and self.toast.isVisible():
            self.toast.reposition()

    def _on_error(self, err: str):
        self.install_btn.setEnabled(True)
        self.status_label.setText("Ошибка установки")
        QMessageBox.critical(self, "Ошибка", err)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(3000)
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor("#0A0C10"))
    palette.setColor(QPalette.WindowText, QColor("#E6EDF3"))
    palette.setColor(QPalette.Base, QColor("#0A0C10"))
    palette.setColor(QPalette.AlternateBase, QColor("#131720"))
    palette.setColor(QPalette.Text, QColor("#E6EDF3"))
    palette.setColor(QPalette.Button, QColor("#1C2230"))
    palette.setColor(QPalette.ButtonText, QColor("#E6EDF3"))
    app.setPalette(palette)
    app.setFont(QFont("Segoe UI", 10))
    win = ProminenceInstallerWindow()
    win.showMaximized()
    sys.exit(app.exec())
