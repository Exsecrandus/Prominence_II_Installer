import os
import sys
from pathlib import Path


def _load_env_file():
    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parent / ".env",
        Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / ".env",
    ]
    for env_path in candidates:
        if env_path.exists() and env_path.is_file():
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                os.environ.setdefault(k, v)
            break


_load_env_file()

BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))

GDRIVE_FILE_ID = os.environ.get("GDRIVE_FILE_ID", "1CJ5E42ZVhhTcQnWItJV0yDuZJDk6vm-E")
PROTON_URL = os.environ.get("PROTON_URL", "https://drive.proton.me/urls/5ABZZ4951C#8VzHC6HdeayE")
JAVA_17_URL = os.environ.get(
    "JAVA_17_URL",
    "https://api.adoptium.net/v3/binary/latest/17/ga/windows/x64/jre/hotspot/normal/eclipse",
)
FABRIC_META_INSTALLER = os.environ.get(
    "FABRIC_META_INSTALLER",
    "https://meta.fabricmc.net/v2/versions/installer",
)
ICON_PATH = BASE_DIR / os.environ.get("ICON_PATH", "bin/prominence_icon.png")
EXPECTED_ARCHIVE_MB = float(os.environ.get("EXPECTED_ARCHIVE_MB", "1572"))
