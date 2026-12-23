# Prominence II: Hasturian Era (RU) — Установщик

Графический установщик русской версии сборки **Prominence II: Hasturian Era** для Windows.

## Возможности
- Поддержка популярных лаунчеров: Minecraft Launcher (официальный / SKLauncher), Prism Launcher, CurseForge App, Modrinth App, Legacy Launcher, MultiMC.
- Автоматическая загрузка архива сборки с Google Drive или Proton Drive, либо установка из локального архива (`.zip`, `.rar`, `.7z`).
- Резервное копирование существующей папки `mods/` перед установкой и сохранение существующих миров в `saves/`.
- Автоматическая проверка и установка Java 17 (Eclipse Temurin).
- Установка ядра Fabric Loader 1.20.1 и создание профиля с оптимальными JVM-аргументами (для лаунчеров, которым это требуется).
- Базовая настройка `options.txt` (русский язык, ресурспак русификатора, параметры производительности).

## Требования
- Windows 10/11 (x64)
- Python 3.10+ (для запуска из исходников и сборки)
- Microsoft Edge или Google Chrome (для загрузки через Proton Drive)
- 7-Zip (опционально, для распаковки локальных `.7z`-архивов)

## Запуск из исходников
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

При необходимости скопируйте `.env.example` в `.env` и укажите свои параметры.

## Сборка EXE
```powershell
build_exe.bat
```

Готовый файл создаётся в `dist\Prominence_II_RU_Installer.exe`.

## Подпись кода
Бесплатная подпись Windows-сборок предоставляется [SignPath.io](https://signpath.io/), сертификат выпущен [SignPath Foundation](https://signpath.org/).

- **Авторы и мейнтейнеры:** [Exsecrandus](https://github.com/Exsecrandus) (сборка, ревью и выпуск релизов).
- **Политика конфиденциальности:** приложение не собирает и не передаёт персональные данные пользователей.

## Лицензия
Проект распространяется под лицензией [MIT](LICENSE).
