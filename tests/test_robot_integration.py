"""Compare protected source blocks without importing or starting the application."""

import ast
import hashlib
import importlib.util
import subprocess
import sys
from math import isnan
from types import ModuleType, SimpleNamespace
from pathlib import Path

BASELINE = {
    'RobotThread':
        'f402977b119b211fabaf067d0df2e27862450a782246913b70eebc5a2a56b82d',
    'CameraThread':
        '8c164a22db478b3508aaa825068f7c8af6c47f91bcb64e4bab103acd357aba26',
    'Presence':
        '1aac9c82f53b1dff10c436fd499ac374c3c59cc8ecb015f087c860f7c4942552',
    'MainWindow.set_running':
        '95b3b183a20c0c435b9f45d0abb28e36cdc43cbb8372402aaa1796ae06bf21aa',
    'MainWindow.start_camera':
        '3f594d89269b0e9ddf5f0171a50d92ae2822c80d332024da994a8731963aea03',
    'MainWindow.update_arm_button':
        '7b25fb11e5faff68630cf8358a51f889aeee9fe6e274034538a70d7cf7a615ff',
    'MainWindow.arm_robot':
        '945489ca20e5fbf7ae0ca79ef493215113991644a585341dad8097d018d73865',
    'MainWindow.disarm_robot':
        'b9d8ecca67a298af1cba6c730a3a8f1b13e86a0852f562911f2e04cf07a57306',
    'MainWindow.robot_error':
        'c457eccc82157b77c5e963c9e9bc1fa9925c5ece362745fa9b01b831de71e3e0',
    'MainWindow.robot_finished':
        'b2a009b97ad09fec76ff07acfab162f1531778d0200007b934b2ba5ae2191ba7',
    'MainWindow.camera_settings':
        'bf8fdd1c91872679c6444f68a7582064f31eec78f111e48ece19052af48d5196',
    'MainWindow.change_confidence':
        'b2e5931604f4a7cc435b7cc5d062eddbe5329d2cd87df5f01a0eefa2fa5e6afa',
    'MainWindow.stop_camera':
        '9adef73bdd8794fad4202b2277cdfb6733875b4adcb0f8aaca25858234015396',
    'MainWindow.show_error':
        '324398bb8d8df3546b18531851a9e1f43c9d425b133e48b73e955ddc59bde1cb',
    'MainWindow.closeEvent':
        'e1d0e9aa7b76b050e952e863f758654a1663b4a36691553a0be1eb17d5b3450f',
}


def protected_blocks(data):
    syntax = ast.parse(data)
    lines = data.splitlines(keepends=True)
    classes = {node.name: node for node in syntax.body if isinstance(node, ast.ClassDef)}
    blocks = {name: classes[name] for name in ('RobotThread', 'CameraThread', 'Presence')}
    for node in classes['MainWindow'].body:
        if isinstance(node, ast.FunctionDef) and node.name in {
            'arm_robot', 'disarm_robot', 'update_arm_button', 'start_camera', 'camera_settings',
            'stop_camera', 'robot_error', 'robot_finished', 'show_error', 'set_running',
            'change_confidence', 'closeEvent',
        }:
            blocks['MainWindow.' + node.name] = node
    return {name: ''.join(lines[node.lineno - 1:node.end_lineno]) for name, node in blocks.items()}

def test_protected_operator_source():
    source = (Path(__file__).resolve().parents[1] / 'robot_vision_studio_shared_ui.py').read_text(encoding='utf-8')
    assert {name: hashlib.sha256(block.encode()).hexdigest()
            for name, block in protected_blocks(source).items()} == BASELINE



def test_disarmed_window_with_hardware_imports_stubbed(monkeypatch, tmp_path):
    from PySide6 import QtCore, QtGui, QtTest, QtWidgets

    from ai_engineering_ui import ThemeSelector
    from ai_engineering_ui.theme import apply_theme, select_theme

    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    for name in ('cv2', 'requests', 'ultralytics'):
        stub = ModuleType(name)
        if name == 'ultralytics':
            stub.YOLO = object()
        monkeypatch.setitem(sys.modules, name, stub)

    path = Path(__file__).resolve().parents[1] / 'robot_vision_studio_shared_ui.py'
    spec = importlib.util.spec_from_file_location('robot_studio_smoke', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    select_theme('control-room')
    apply_theme(app)
    settings = QtCore.QSettings(str(tmp_path / 'robot.ini'), QtCore.QSettings.Format.IniFormat)
    window = module.MainWindow(settings)
    try:
        window.resize(1280, 720)
        window.show()
        app.processEvents()
        assert not window.grab().isNull()
        assert window.worker is None and window.robot is None
        assert not window.arm_button.isEnabled()
        assert not window.arm_confirm.isChecked()
        assert window.model.currentText() == 'yolo11s.pt'
        assert window.latency_history.isVisible()
        assert window.footer.direction() == QtWidgets.QBoxLayout.Direction.LeftToRight
        assert 250 <= window.latency_history.width() <= 460
        assert window.arm_button.width() == window.arm_button.sizeHint().width()
        assert window.disarm_button.width() == window.disarm_button.sizeHint().width()
        window.resize(1920, 1080)
        app.processEvents()
        assert window.latency_history.width() <= 460
        assert window.arm_button.width() == window.arm_button.sizeHint().width()
        window.resize(1100, 720)
        app.processEvents()
        assert window.footer.direction() == QtWidgets.QBoxLayout.Direction.TopToBottom
        window.resize(1280, 720)
        app.processEvents()
        assert window.original.picture.height() >= 250
        assert window.original.picture.height() > 2 * window.latency_history.height()
        assert window.latency_history.empty_label.isVisible()
        assert not window.latency_history.samples
        assert not hasattr(window, 'latency_label')
        window.timer.stop()

        # Exercise the confirmation and theme picker with no camera or robot thread.
        window.worker = SimpleNamespace(isInterruptionRequested=lambda: False, take_frame=lambda: None)
        window.arm_confirm.setEnabled(True)
        window.arm_confirm.click()
        assert window.arm_confirm.isChecked()
        assert window.arm_button.isEnabled()
        confirmation_changes = QtTest.QSignalSpy(window.arm_confirm.toggled)
        selector = window.findChild(ThemeSelector)
        for key in ('light-modern', 'control-room'):
            selector.setCurrentIndex(selector.findData(key))
            app.processEvents()
            assert window.arm_confirm.isChecked()
            assert window.arm_button.isEnabled()
            assert window.robot is None
        assert confirmation_changes.count() == 0

        # Deliver two GUI frames without invoking capture or inference.
        image = QtGui.QImage(32, 18, QtGui.QImage.Format.Format_RGB32)
        image.fill(QtGui.QColor('black'))
        frames = iter([(image, image, 25, 24.5, 2, 1), (image, image, 25, 31.5, 2, 1)])
        window.worker.take_frame = lambda: next(frames, None)
        window.worker.settings_requested = SimpleNamespace(is_set=lambda: False)
        window.worker.deleteLater = lambda: None
        window.refresh()
        window.refresh()
        assert list(window.latency_history.samples) == [24.5, 31.5]
        assert window.latency_history.mean_line.value() == 28.0
        assert window.latency_history.mean_label.text() == 'Mean 28.00 ms'
        assert not window.latency_history.empty_label.isVisible()
        window.last_display -= 2
        window.refresh()
        window.refresh()
        assert len(window.latency_history.samples) == 3
        assert isnan(window.latency_history.samples[-1])
        window.finished()
        assert not window.latency_history.samples
        assert not window.latency_history.mean_line.isVisible()
        assert not window.latency_history.mean_label.text()
        assert window.latency_history.empty_label.isVisible()

        window.original.view_toggle.click()
        assert window.annotated.isHidden()
        window.original.view_toggle.click()
        assert not window.annotated.isHidden()
    finally:
        window.worker = None
        window.close()



def test_direct_checkout_launch_prefers_matching_widgets(tmp_path, monkeypatch):
    stale_package = tmp_path / 'ai_engineering_ui'
    stale_package.mkdir()
    (stale_package / '__init__.py').write_text(
        "raise RuntimeError('Imported an older installed UI package')", encoding='utf-8')
    launcher = """
import runpy
import sys
from pathlib import Path
from types import ModuleType

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

for name in ('cv2', 'requests', 'ultralytics'):
    sys.modules[name] = ModuleType(name)
sys.modules['ultralytics'].YOLO = object()
script = Path(sys.argv[1])
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, sys.argv[2])

def verify_window():
    import ai_engineering_ui

    expected = script.parent / 'src' / 'ai_engineering_ui' / '__init__.py'
    assert Path(ai_engineering_ui.__file__).resolve() == expected
    window, = [widget for widget in QApplication.topLevelWidgets()
               if hasattr(widget, 'latency_history')]
    assert window.latency_history.mean_label is not None
    assert window.worker is None
    assert window.robot is None
    return 0

QApplication.exec = staticmethod(verify_window)
runpy.run_path(str(script), run_name='__main__')
"""
    script = Path(__file__).resolve().parents[1] / 'robot_vision_studio_shared_ui.py'
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    monkeypatch.setenv('PYTHONPATH', str(tmp_path))
    result = subprocess.run(
        [sys.executable, '-c', launcher, str(script), str(tmp_path)],
        cwd=tmp_path, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0, result.stderr
