import os
from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass
class LauncherInfo:
    id: str
    name: str
    subtitle: str
    path: Path
    detected: bool
    needs_fabric_core: bool = True


def detect_launchers() -> List[LauncherInfo]:
    appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    userprofile = Path(os.environ.get("USERPROFILE", Path.home()))

    mc_default = appdata / ".minecraft"
    prism_instances = appdata / "PrismLauncher" / "instances"
    multimc_instances = appdata / "MultiMC" / "instances"
    curseforge_instances = userprofile / "curseforge" / "minecraft" / "Instances"
    modrinth_profiles = appdata / "ModrinthApp" / "profiles"
    tlauncher_legacy = appdata / ".tlauncher" / "legacy" / "Minecraft"

    candidates = [
        LauncherInfo(
            id="official",
            name="Minecraft Launcher (Официальный / SKLauncher)",
            subtitle="Изолированный профиль (.minecraft/profiles/Prominence II RU)",
            path=mc_default / "profiles" / "Prominence II RU",
            detected=mc_default.exists(),
            needs_fabric_core=True,
        ),
        LauncherInfo(
            id="prism",
            name="Prism Launcher",
            subtitle="Экземпляры PrismLauncher (создастся папка Prominence II RU)",
            path=prism_instances / "Prominence II RU" / ".minecraft",
            detected=prism_instances.exists(),
            needs_fabric_core=False,
        ),
        LauncherInfo(
            id="curseforge",
            name="CurseForge App",
            subtitle="Профили CurseForge Minecraft",
            path=curseforge_instances / "Prominence II Hasturian Era",
            detected=curseforge_instances.exists(),
            needs_fabric_core=False,
        ),
        LauncherInfo(
            id="modrinth",
            name="Modrinth App",
            subtitle="Профили ModrinthApp",
            path=modrinth_profiles / "Prominence II Hasturian Era",
            detected=modrinth_profiles.exists(),
            needs_fabric_core=False,
        ),
        LauncherInfo(
            id="legacy",
            name="Legacy Launcher",
            subtitle="Отдельная директория Legacy Launcher",
            path=tlauncher_legacy if tlauncher_legacy.exists() else mc_default,
            detected=tlauncher_legacy.exists(),
            needs_fabric_core=True,
        ),
        LauncherInfo(
            id="multimc",
            name="MultiMC",
            subtitle="Экземпляры MultiMC",
            path=multimc_instances / "Prominence II RU" / ".minecraft",
            detected=multimc_instances.exists(),
            needs_fabric_core=False,
        ),
    ]
    return candidates
