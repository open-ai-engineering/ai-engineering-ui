# Open AI Engineering UI

Shared PySide6 presentation components for engineering applications. Control Room is the default among ten Stereo Vision Studio themes. The offline Widget Gallery shows simulated telemetry, real shared widgets, and synthetic camera feeds.

## Install and run

Use Python 3.11 or 3.12. From this checkout in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ".[test]"
ai-engineering-ui-gallery
# Equivalent entry point
python -m ai_engineering_ui.gallery
```

On Linux, activate with `source .venv/bin/activate`. Use **F11** for fullscreen and **Esc** to exit. The theme selector remembers the choice.

## Robot Vision Studio integration

From the existing Windows Robot Vision Studio environment, install the package into that same environment, then launch the integrated copy:

```powershell
python -m pip install .
python .\robot_vision_studio_shared_ui.py
```

A direct launch from this checkout uses the matching UI source under `src/`. The operator environment supplies its existing OpenCV, Requests, Ultralytics, YOLO11s weights, DirectShow camera and controller configuration. The gallery runs without these dependencies. The application starts disarmed. YOLO person detection is an operational activation trigger. Visitors must stay outside the guarded motion area. Detection is not a safety-rated protective device.

## Repository layout

| Path | Contents |
| --- | --- |
| `src/ai_engineering_ui/` | Public widgets, theme, vector icons and runnable gallery |
| `robot_vision_studio_shared_ui.py` | Operator application with shared presentation components |
| `tests/` | Formatting, themes, offscreen Qt, and protected operator source checks |
| `docs/` | Design system, API, application guidance, migration, and architecture decision |
| `.github/workflows/ci.yml` | Windows and Linux CI for Python 3.11 and 3.12 |

## Verify

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
ruff check .
python -m pytest
python -m compileall -q src tests robot_vision_studio_shared_ui.py
python -m build
ai-engineering-ui-gallery --smoke-test
python -m ai_engineering_ui.gallery --smoke-test
```

See the [design system](docs/DESIGN_SYSTEM.md), [widget catalog](docs/WIDGET_CATALOG.md), [application guidelines and acceptance checklist](docs/APPLICATION_GUIDELINES.md), and [migration guide](docs/MIGRATION_GUIDE.md). The code is distributed under [MIT](LICENSE). See [source attribution and provenance](NOTICE.md).
