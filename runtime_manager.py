import base64
import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path
from typing import Callable, Optional

import requests

from config import FABRIC_META_INSTALLER, ICON_PATH, JAVA_17_URL

OPTIMAL_JVM_ARGS = (
    "-XX:+UseG1GC -XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=200 "
    "-XX:+UnlockExperimentalVMOptions -XX:+DisableExplicitGC -XX:G1NewSizePercent=30 "
    "-XX:G1MaxNewSizePercent=40 -XX:G1HeapRegionSize=8M -XX:G1ReservePercent=20 "
    "-XX:G1HeapWastePercent=5 -XX:G1MixedGCCountTarget=4 -XX:InitiatingHeapOccupancyPercent=15 "
    "-XX:G1MixedGCLiveThresholdPercent=90 -XX:G1RSetUpdatingPauseTimePercent=5 "
    "-XX:SurvivorRatio=32 -XX:+PerfDisableSharedMem -XX:MaxTenuringThreshold=1"
)


def find_java_17() -> Optional[str]:
    local_app = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    candidates = [
        local_app / "Prominence_II_RU" / "java-17" / "bin" / "javaw.exe",
        local_app
        / "Packages"
        / "Microsoft.4297127D64EC6_8wekyb3d8bbwe"
        / "LocalCache"
        / "Local"
        / "runtime"
        / "java-runtime-gamma"
        / "windows-x64"
        / "java-runtime-gamma"
        / "bin"
        / "javaw.exe",
        Path(r"C:\Program Files\Java\jdk-17\bin\javaw.exe"),
    ]
    for base in [
        Path(r"C:\Program Files\Java"),
        Path(r"C:\Program Files\Eclipse Adoptium"),
        Path(r"C:\Program Files\BellSoft"),
        Path(r"C:\Program Files\Zulu"),
    ]:
        if base.exists():
            for d in sorted(base.iterdir(), reverse=True):
                if "17" in d.name:
                    candidates.append(d / "bin" / "javaw.exe")

    for c in candidates:
        if c.exists():
            return str(c).replace("\\", "/")
    return None


def ensure_java_17(
    temp_dir: Path,
    on_progress: Optional[Callable[[int, str], None]] = None,
    is_cancelled: Optional[Callable[[], bool]] = None,
) -> str:
    existing = find_java_17()
    if existing:
        if on_progress:
            on_progress(100, "Java 17 найдена...")
        return existing

    local_app = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    java_dest = local_app / "Prominence_II_RU" / "java-17"
    java_zip = temp_dir / "jre17.zip"

    if on_progress:
        on_progress(5, "Скачивание Java 17 (Eclipse Temurin)...")

    with requests.get(JAVA_17_URL, stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0) or 0)
        recv = 0
        with open(java_zip, "wb") as f:
            for chunk in r.iter_content(chunk_size=131072):
                if is_cancelled and is_cancelled():
                    raise RuntimeError("Установка отменена пользователем.")
                if chunk:
                    f.write(chunk)
                    recv += len(chunk)
                    if on_progress and total > 0:
                        pct = int((recv / total) * 80)
                        on_progress(
                            pct,
                            f"Скачивание Java 17: {recv / (1024*1024):.1f} / {total / (1024*1024):.1f} МБ",
                        )

    if on_progress:
        on_progress(85, "Распаковка Java 17...")

    extract_tmp = temp_dir / "jre17_extract"
    with zipfile.ZipFile(java_zip, "r") as zf:
        zf.extractall(extract_tmp)

    entries = [d for d in extract_tmp.iterdir() if d.is_dir()]
    src_root = entries[0] if len(entries) == 1 else extract_tmp
    if java_dest.exists():
        shutil.rmtree(java_dest, ignore_errors=True)
    java_dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src_root), str(java_dest))

    javaw = find_java_17()
    if not javaw:
        raise RuntimeError("Не удалось установить Java 17.")
    if on_progress:
        on_progress(100, "Java 17 установлена.")
    return javaw


def get_bundled_icon() -> Optional[Path]:
    return ICON_PATH if ICON_PATH.exists() else None


def detect_fabric_version(mc_dir: Path) -> str:
    manifest = mc_dir / "manifest.json"
    if manifest.exists():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for ml in data.get("minecraft", {}).get("modLoaders", []):
                lid = ml.get("id", "")
                if lid.startswith("fabric-"):
                    return lid.split("-", 1)[1]
        except Exception:
            pass
    return "0.19.5"


def is_prism_or_multimc(mc_dir: Path) -> bool:
    return mc_dir.name == ".minecraft" and mc_dir.parent.parent.name.lower() == "instances"


def is_curseforge(mc_dir: Path) -> bool:
    parts = [p.lower() for p in mc_dir.parts]
    return "curseforge" in parts and "instances" in parts


def configure_prism_instance(mc_dir: Path, java17_path: Optional[str]):
    inst_dir = mc_dir.parent
    fabric_ver = detect_fabric_version(mc_dir)

    icon_key = "default"
    icon_src = get_bundled_icon()
    if icon_src:
        icons_dir = inst_dir.parent.parent / "icons"
        icons_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(icon_src, icons_dir / "prominence_ii.png")
        icon_key = "prominence_ii"

    cfg_path = inst_dir / "instance.cfg"
    if not cfg_path.exists():
        lines = [
            "InstanceType=OneSix",
            f"name={inst_dir.name}",
            f"iconKey={icon_key}",
            "OverrideMemory=true",
            "MinMemAlloc=4096",
            "MaxMemAlloc=8192",
            f"JvmArgs={OPTIMAL_JVM_ARGS}",
        ]
        if java17_path:
            lines.append("OverrideJavaLocation=true")
            lines.append(f"JavaPath={java17_path}")
        cfg_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    mmc_path = inst_dir / "mmc-pack.json"
    if not mmc_path.exists():
        mmc_data = {
            "components": [
                {
                    "cachedName": "LWJGL 3",
                    "cachedVersion": "3.3.1",
                    "cachedVolatile": True,
                    "dependencyOnly": True,
                    "uid": "org.lwjgl3",
                    "version": "3.3.1",
                },
                {
                    "cachedName": "Minecraft",
                    "cachedRequires": [{"suggests": "3.3.1", "uid": "org.lwjgl3"}],
                    "cachedVersion": "1.20.1",
                    "important": True,
                    "uid": "net.minecraft",
                    "version": "1.20.1",
                },
                {
                    "cachedName": "Intermediary Mappings",
                    "cachedRequires": [{"equals": "1.20.1", "uid": "net.minecraft"}],
                    "cachedVersion": "1.20.1",
                    "cachedVolatile": True,
                    "dependencyOnly": True,
                    "uid": "net.fabricmc.intermediary",
                    "version": "1.20.1",
                },
                {
                    "cachedName": "Fabric Loader",
                    "cachedRequires": [{"uid": "net.fabricmc.intermediary"}],
                    "cachedVersion": fabric_ver,
                    "uid": "net.fabricmc.fabric-loader",
                    "version": fabric_ver,
                },
            ],
            "formatVersion": 1,
        }
        mmc_path.write_text(json.dumps(mmc_data, indent=4, ensure_ascii=False), encoding="utf-8")


def configure_curseforge_instance(mc_dir: Path):
    fabric_ver = detect_fabric_version(mc_dir)
    inst_file = mc_dir / "minecraftinstance.json"
    data = {}
    if inst_file.exists():
        try:
            data = json.loads(inst_file.read_text(encoding="utf-8"))
        except Exception:
            data = {}

    data["name"] = mc_dir.name
    data["gameVersion"] = "1.20.1"
    data["installPath"] = str(mc_dir)
    data["isValid"] = True
    data["allocatedMemory"] = max(int(data.get("allocatedMemory", 0) or 0), 8192)
    data["baseModLoader"] = {
        "name": f"fabric-{fabric_ver}-1.20.1",
        "type": 4,
        "minecraftVersion": "1.20.1",
        "forgeVersion": fabric_ver,
        "downloadUrl": "",
        "filename": "",
        "installMethod": 0,
        "latest": False,
        "recommended": False,
        "versionJson": "",
    }
    inst_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def install_fabric_and_profile(temp_dir: Path, game_dir: Path, java17_path: Optional[str]):
    java_exe = str(Path(java17_path).with_name("java.exe")) if java17_path else shutil.which("java")
    if not java_exe or not Path(java_exe).exists():
        java_exe = shutil.which("java")
    if not java_exe:
        raise RuntimeError("Java 17 не найдена для установки ядра Fabric.")

    if game_dir.parent.name.lower() == "profiles" and game_dir.parent.parent.name.lower() == ".minecraft":
        launcher_root = game_dir.parent.parent
    else:
        launcher_root = game_dir

    profiles_file = launcher_root / "launcher_profiles.json"
    if not profiles_file.exists():
        profiles_file.write_text('{"profiles":{}}', encoding="utf-8")

    resp = requests.get(FABRIC_META_INSTALLER, timeout=15)
    resp.raise_for_status()
    installers = resp.json()
    if not installers:
        raise RuntimeError("Не удалось получить версию Fabric Installer.")

    installer_url = installers[0]["url"]
    installer_jar = temp_dir / "fabric-installer.jar"
    with requests.get(installer_url, stream=True, timeout=30) as r:
        r.raise_for_status()
        with open(installer_jar, "wb") as f:
            shutil.copyfileobj(r.raw, f)

    cmd = [java_exe, "-jar", str(installer_jar), "client", "-dir", str(launcher_root), "-mcversion", "1.20.1"]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=120,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode != 0:
        details = (result.stderr or result.stdout or "").strip()
        msg = f"Ошибка установки ядра Fabric (код {result.returncode})."
        if details:
            msg = f"{msg} {details[:300]}"
        raise RuntimeError(msg)

    versions_dir = launcher_root / "versions"
    fabric_ver_id = None
    if versions_dir.exists():
        candidates = sorted(
            [d.name for d in versions_dir.iterdir() if d.is_dir() and "fabric-loader" in d.name and "1.20.1" in d.name],
            reverse=True,
        )
        if candidates:
            fabric_ver_id = candidates[0]

    if fabric_ver_id:
        try:
            pdata = json.loads(profiles_file.read_text(encoding="utf-8"))
        except Exception:
            pdata = {}
        if not isinstance(pdata, dict):
            pdata = {}
        profiles = pdata.setdefault("profiles", {})
        prof = {
            "name": "Prominence II (RU)",
            "type": "custom",
            "lastVersionId": fabric_ver_id,
            "gameDir": str(game_dir),
            "javaArgs": f"-Xms4G -Xmx8G {OPTIMAL_JVM_ARGS}",
        }
        if java17_path:
            prof["javaDir"] = java17_path
        icon_src = get_bundled_icon()
        if icon_src:
            b64 = base64.b64encode(icon_src.read_bytes()).decode("ascii")
            prof["icon"] = f"data:image/png;base64,{b64}"
        profiles["prominence_ii_ru"] = prof
        profiles_file.write_text(json.dumps(pdata, indent=2, ensure_ascii=False), encoding="utf-8")


def configure_options_txt(mc_dir: Path):
    options_file = mc_dir / "options.txt"
    lines = options_file.read_text(encoding="utf-8", errors="replace").splitlines() if options_file.exists() else []

    has_lang = False
    has_packs = False
    new_lines = []
    for line in lines:
        if line.startswith("lang:"):
            new_lines.append("lang:ru_ru")
            has_lang = True
        elif line.startswith("resourcePacks:"):
            raw_val = line.split(":", 1)[1].strip()
            try:
                packs = json.loads(raw_val)
                if not isinstance(packs, list):
                    packs = ["vanilla", "fabric"]
            except Exception:
                packs = ["vanilla", "fabric"]
            if "file/Prominence_II_RU" not in packs:
                packs.append("file/Prominence_II_RU")
            new_lines.append(f"resourcePacks:{json.dumps(packs, ensure_ascii=False)}")
            has_packs = True
        else:
            new_lines.append(line)

    if not has_lang:
        new_lines.append("lang:ru_ru")
    if not has_packs:
        new_lines.append('resourcePacks:["vanilla","fabric","file/Prominence_II_RU"]')

    perf_defaults = {
        "mipmapLevels": "1",
        "guiScale": "2",
        "renderDistance": "12",
        "simulationDistance": "8",
        "entityDistanceScaling": "0.85",
        "biomeBlendRadius": "2",
        "particles": "1",
        "enableVsync": "false",
        "maxFps": "260",
        "entityShadows": "false",
        "renderClouds": '"fast"',
        "graphicsMode": "1",
        "ao": "true",
    }
    updated_lines = []
    seen_keys = set()
    for line in new_lines:
        if ":" in line:
            k = line.split(":", 1)[0]
            seen_keys.add(k)
            if k in perf_defaults:
                updated_lines.append(f"{k}:{perf_defaults[k]}")
                continue
        updated_lines.append(line)

    for k, v in perf_defaults.items():
        if k not in seen_keys:
            updated_lines.append(f"{k}:{v}")

    options_file.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")
