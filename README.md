# Unlimited-SVG Studio

Полностью локальное Windows GUI-приложение и CLI/API-инструмент для конвертации растровых изображений (PNG, JPG, WebP, логотипов, схем, UI-скриншотов, фото) в редактируемый векторный **SVG** на базе модели **[baidu/Unlimited-SVG](https://huggingface.co/baidu/Unlimited-SVG)**.

Все зависимости, Python-окружение (`.venv`), кэш и веса модели хранятся **строго внутри папки проекта**.

## Возможности
- **100% локально на GPU (CUDA)** — ускорение на видеокарте NVIDIA (BF16 / FP16), мониторинг VRAM, загрузки GPU и температуры в реальном времени.
- **Drag & Drop** — перетаскивайте отдельные картинки или целые папки прямо в окно программы.
- **Пакетная очередь** — добавление паками/папками, изменение порядка, пауза, отмена текущей генерации, повтор, автосохранение.
- **Наблюдение в реальном времени** — потоковый рендеринг SVG штрих-заштрихом (`LIVE`) + просмотр SVG-кода в реальном времени.
- **Режимы просмотра** — Сплит (Оригинал / SVG), Интерактивный слайдер «До/После», Только SVG, SVG Код, зум/шахматный фон.
- **5 тем оформления** — Obsidian Dark, Midnight Neon, Studio Light, Nordic Frost, Solarized Dusk.
- **CLI и REST API для ИИ-агентов и скриптов** — конвертация из терминала (`--json`, `--stdout`), пакетная обработка папок и headless HTTP API.
- **Standalone-билдер** — сборка портативных `UnlimitedSVG-Studio.exe` (GUI) и `UnlimitedSVG-CLI.exe` (CLI) через `build.ps1`.

## Быстрый старт (GUI)
- Dev-режим: `run.bat`
- Standalone: `dist\UnlimitedSVG-Studio\UnlimitedSVG-Studio.exe`

## Использование через CLI (для ИИ и автоматизации)
В dev-режиме используйте `ulsvg.bat`, в standalone-сборке — `dist\UnlimitedSVG-Studio\UnlimitedSVG-CLI.exe`:

```powershell
# Проверка GPU и статуса модели (JSON)
.\ulsvg.bat status --json

# Конвертация одной картинки в указанный файл (JSON-ответ для ИИ)
.\ulsvg.bat convert input.png -o output.svg --json

# Вывод чистого SVG прямо в stdout (удобно для pipe)
.\ulsvg.bat convert input.png --stdout

# Пакетная конвертация целой папки с фото (temperature 0.6)
.\ulsvg.bat convert .\photos_pack -r -o .\svg_out --temp 0.6 --json

# Запуск headless API-сервера с предзагрузкой модели в VRAM
.\ulsvg.bat serve --port 8765 --preload
```

### Синхронный REST API (`POST /api/v1/vectorize`)
Когда запущен `serve` (или GUI), внешние инструменты могут отправлять запросы:
```bash
curl -X POST "http://127.0.0.1:8765/api/v1/vectorize" \
  -H "Content-Type: application/json" \
  -d '{"path": "E:/images/logo.png", "temperature": 0.0, "base_size": 2048}'
```
Или загрузить файл через `multipart/form-data` (`-F file=@logo.png`), добавив `?raw=true` для получения чистого `image/svg+xml`.

## Сборка Standalone-версии (.exe)
```powershell
.\build.ps1
```
Готовая сборка появится в `dist\UnlimitedSVG-Studio\` (`UnlimitedSVG-Studio.exe` + `UnlimitedSVG-CLI.exe`).
