# ruff: noqa: E402 -- preserve early fault handler before native imports.
import sys
import faulthandler
faulthandler.enable()
import time
import threading
from pathlib import Path
import cv2
import requests
from ultralytics import YOLO
from PySide6.QtCore import Qt, QSettings, QThread, Signal, QTimer
from PySide6.QtGui import QImage, QShortcut, QKeySequence
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel,
    QPushButton, QComboBox, QSlider, QVBoxLayout, QHBoxLayout, QBoxLayout, QFrame,
    QMessageBox, QFileDialog)

if __name__ == '__main__':
    # A direct checkout launch must use the widgets shipped with this script.
    source_root = Path(__file__).resolve().parent / 'src'
    if (source_root / 'ai_engineering_ui' / '__init__.py').is_file():
        sys.path.insert(0, str(source_root))

from ai_engineering_ui import (
    ApplicationHeader, CameraTile, CheckBox, HistoryChart, KpiCard, StatusPill, ThemeSelector,
)
from ai_engineering_ui.theme import apply_theme, load_theme_setting, select_theme


# Robot settings (calibrated values from the supplied working script).
ROBOT_IP = "192.168.0.100"
BASE_URL = f"http://{ROBOT_IP}:8080"
MOVE_TIME = 1000
TIMEOUT = 15
PRESENCE_TIMEOUT = 1.5  # stale vision must not start another transfer
ABSENCE_GRACE = 0.5


class Presence:
    def __init__(self):
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        with self.lock:
            self.last_frame = 0.0
            self.last_person = 0.0

    def update(self, person):
        now = time.monotonic()
        with self.lock:
            self.last_frame = now
            if person:
                self.last_person = now

    def active(self):
        now = time.monotonic()
        with self.lock:
            return (now - self.last_frame <= PRESENCE_TIMEOUT and
                    now - self.last_person <= ABSENCE_GRACE)


class RobotThread(QThread):
    status = Signal(str)
    error = Signal(str)

    def __init__(self, presence):
        super().__init__()
        self.presence = presence
        self.session = None

    def command(self, **data):
        response = self.session.post(f"{BASE_URL}/command", json=data,
                                     timeout=TIMEOUT)
        result = response.json()
        if not response.ok or not result.get("ok"):
            raise RuntimeError(str(result))
        return result

    def named(self, location):
        self.command(command="move", location=location, height="high",
                     duration_ms=MOVE_TIME)

    def xyz(self, x, y, z):
        self.command(command="move", x=x, y=y, z=z, duration_ms=MOVE_TIME)

    def suction(self, state):
        self.command(command="suction", state=state)

    def positions(self):
        response = self.session.get(f"{BASE_URL}/positions", timeout=TIMEOUT)
        response.raise_for_status()
        result = response.json()
        if not result.get("ok"):
            raise RuntimeError(str(result))
        return result["positions"]

    def transfer(self, source, target, source_xy, target_xy, drop_z):
        # Complete the current pick/place before pausing. Never abandon
        # a payload midway merely because a detection disappears.
        self.named(source)
        self.xyz(*source_xy, 77)
        self.suction("on")
        time.sleep(0.5)
        self.named(source)
        self.named(target)
        self.xyz(*target_xy, drop_z)
        self.suction("off")
        time.sleep(1.5)
        self.named(target)
        self.named("WAIT")

    def run(self):
        fault = False
        try:
            with requests.Session() as session:
                self.session = session
                self.status.emit("Checking calibrated positions...")
                positions = self.positions()
                p1 = tuple(positions["P1"]["high"][:2])
                p3 = tuple(positions["P3"]["high"][:2])
                # Operator must confirm that the object begins at P1.
                at_p1 = True
                waiting = False
                while not self.isInterruptionRequested():
                    if not self.presence.active():
                        if not waiting:
                            self.status.emit("Armed | Waiting for person")
                            waiting = True
                        self.msleep(100)
                        continue
                    waiting = False
                    source, target = ("P1", "P3") if at_p1 else ("P3", "P1")
                    self.status.emit(f"Moving {source} -> {target}")
                    if at_p1:
                        self.transfer(source, target, p1, p3, 84)
                    else:
                        self.transfer(source, target, p3, p1, 83)
                    at_p1 = not at_p1
                    # Original dwell above P3 is now at calibrated WAIT.
                    until = time.monotonic() + (3.0 if not at_p1 else 0.0)
                    while time.monotonic() < until and not self.isInterruptionRequested():
                        self.msleep(100)
                self.status.emit(f"Disarmed | Object last placed at {'P1' if at_p1 else 'P3'}")
        except Exception as exc:
            fault = True
            self.error.emit(f"Robot fault: {exc}. No automatic retry. Inspect robot and payload before rearming.")
        finally:
            self.session = None
            if fault:
                pass  # Preserve the detailed fault message in the GUI.


class CameraThread(QThread):
    status = Signal(str)
    error = Signal(str)

    def __init__(self, camera, model, width, height, fps, confidence, presence):
        super().__init__()
        self.camera = camera
        self.presence = presence
        self.model_path = model
        self.width = width
        self.height = height
        self.fps = fps
        self.confidence = confidence
        self.lock = threading.Lock()
        self.settings_requested = threading.Event()
        self.latest = None

    def set_confidence(self, value):
        with self.lock:
            self.confidence = value

    def open_settings(self):
        with self.lock:
            self.latest = None
        self.settings_requested.set()

    def take_frame(self):
        with self.lock:
            data = self.latest
            self.latest = None
            return data

    @staticmethod
    def to_image(frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        return QImage(rgb.data, w, h, rgb.strides[0],
                      QImage.Format.Format_RGB888).copy()

    def run(self):
        cap = None
        try:
            self.status.emit('Loading YOLO model on CPU...')
            model = YOLO(self.model_path, task='detect')
            if self.isInterruptionRequested():
                return
            self.status.emit('Opening DirectShow camera...')
            cap = cv2.VideoCapture(self.camera, cv2.CAP_DSHOW)
            if not cap.isOpened():
                raise RuntimeError('Cannot open camera with DirectShow. Check camera index and other applications.')
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_FPS, self.fps)
            actual = (f'{int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))} x '
                      f'{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))} @ '
                      f'{cap.get(cv2.CAP_PROP_FPS):g} FPS (reported)')
            running_status = f'CPU | DirectShow | {actual}'
            self.status.emit(running_status)
            smooth_fps = 0.0
            failures = 0
            while not self.isInterruptionRequested():
                # Run the native property dialog on the capture-owning thread.
                # The driver, not OpenCV, determines which controls appear.
                if self.settings_requested.is_set():
                    self.settings_requested.clear()
                    self.presence.reset()
                    self.status.emit('Camera settings: choose 50 Hz or 60 Hz if available.')
                    try:
                        cap.set(cv2.CAP_PROP_SETTINGS, 1)
                        # Some DirectShow implementations return False even
                        # when the property dialog has been displayed.
                    except cv2.error as exc:
                        self.status.emit(f'Camera settings unavailable: {exc}')
                    smooth_fps = 0.0
                    self.status.emit(running_status + ' | Verify anti-flicker in driver settings')
                if self.isInterruptionRequested():
                    break
                start = time.perf_counter()
                ok, frame = cap.read()
                if not ok:
                    self.presence.reset()
                    failures += 1
                    if failures >= 30:
                        raise RuntimeError('Camera stopped delivering frames.')
                    self.msleep(30)
                    continue
                failures = 0
                with self.lock:
                    confidence = self.confidence
                result = model.predict(frame, device='cpu', imgsz=640,
                                       conf=confidence, verbose=False)[0]
                person_count = 0
                if result.boxes is not None:
                    person_count = sum(
                        str(result.names[int(cls)]).lower() == 'person'
                        for cls in result.boxes.cls.cpu().tolist())
                if not self.isInterruptionRequested():
                    self.presence.update(person_count > 0)
                annotated = result.plot(labels=True, conf=True, boxes=True)
                count = len(result.boxes) if result.boxes is not None else 0
                original = self.to_image(frame)
                detected = self.to_image(annotated)
                fps = 1 / max(time.perf_counter() - start, 1e-6)
                smooth_fps = fps if smooth_fps == 0 else .9 * smooth_fps + .1 * fps
                with self.lock:
                    self.latest = (original, detected, smooth_fps,
                                   result.speed.get('inference', 0), count, person_count)
        except Exception as exc:
            self.error.emit(str(exc))
        finally:
            self.presence.reset()
            if cap is not None:
                cap.release()
            if self.isInterruptionRequested():
                self.status.emit('Stopped')


class MainWindow(QMainWindow):
    def __init__(self, settings):
        super().__init__()
        self.worker = None
        self.robot = None
        self.presence = Presence()
        self.setWindowTitle('AI ENGINEERING — ROBOT VISION STUDIO')
        self.resize(1400, 800)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(5)
        header = ApplicationHeader('Robot Vision Studio')
        self.camera_chip = StatusPill('Camera')
        self.yolo_chip = StatusPill('YOLO')
        self.robot_chip = StatusPill('Robot')
        for chip in (self.camera_chip, self.yolo_chip, self.robot_chip):
            header.add_action(chip)
        header.add_action(ThemeSelector(settings))
        layout.addWidget(header)
        self.camera_chip.setToolTip('DirectShow camera')
        self.yolo_chip.setToolTip('CPU inference')
        self.robot_chip.setToolTip(f'MaxArm {ROBOT_IP}')
        self.last_display = None
        controls = QHBoxLayout()
        self.camera = QComboBox()
        for i in range(8):
            self.camera.addItem(f'Camera {i}', i)
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.addItems(['yolo11s.pt', 'yolo11n.pt', 'yolo11m.pt'])
        self.browse = QPushButton('Browse')
        self.browse.clicked.connect(self.browse_model)
        self.resolution = QComboBox()
        for w, h in [(1280, 720), (640, 480), (1920, 1080)]:
            self.resolution.addItem(f'{w} x {h}', (w, h))
        self.capture_fps = QComboBox()
        for fps in [25, 30, 50, 60, 15]:
            self.capture_fps.addItem(str(fps), fps)
        for name, widget in [('Camera', self.camera), ('Model', self.model),
                             ('Resolution', self.resolution), ('FPS', self.capture_fps)]:
            controls.addWidget(QLabel(name))
            controls.addWidget(widget)
            if widget is self.model:
                controls.addWidget(self.browse)
        layout.addLayout(controls)
        actions = QHBoxLayout()
        self.start_button = QPushButton('Start Camera')
        self.stop_button = QPushButton('Stop')
        self.settings_button = QPushButton('Camera Settings (50 / 60 Hz)')
        self.settings_button.setToolTip(
            'Anti-flicker: select Power Line Frequency = 50 Hz (UAE), if supported.')
        self.start_button.clicked.connect(self.start_camera)
        self.stop_button.clicked.connect(self.stop_camera)
        self.settings_button.clicked.connect(self.camera_settings)
        for button in [self.start_button, self.stop_button, self.settings_button]:
            actions.addWidget(button)
        self.confidence = QSlider(Qt.Orientation.Horizontal)
        self.confidence.setRange(1, 100)
        self.confidence.setValue(50)
        self.confidence_text = QLabel('0.50')
        self.confidence.valueChanged.connect(self.change_confidence)
        actions.addWidget(QLabel('Confidence'))
        actions.addWidget(self.confidence, 1)
        actions.addWidget(self.confidence_text)
        layout.addLayout(actions)
        stats = QHBoxLayout()
        self.fps_label = self.create_metric(stats, 'FPS', 'FPS', 1)
        self.count_label = self.create_metric(stats, 'Objects')
        self.person_label = self.create_metric(stats, 'People')
        self.latency_history = HistoryChart('Inference latency', 'ms', samples=100, compact=True)
        self.latency_history.setToolTip('Inference latency for the last 100 samples')
        self.latency_history.setMinimumSize(250, 94)
        self.latency_history.setMaximumSize(460, 94)
        stats.addWidget(self.latency_history, 1)
        robot_panel = QFrame()
        robot_panel.setObjectName('kpiCard')
        robot_outer = QVBoxLayout(robot_panel)
        robot_outer.setContentsMargins(10, 6, 10, 6)
        robot_outer.setSpacing(4)
        heading = QLabel('Robot controls')
        heading.setObjectName('overline')
        robot_outer.addWidget(heading)
        self.arm_confirm = CheckBox(
            'Object at P1, calibrated path and WAIT clear, everyone outside guarded area')
        self.arm_confirm.toggled.connect(self.update_arm_button)
        robot_outer.addWidget(self.arm_confirm)
        trigger_note = QLabel(
            'Visitors must remain outside the guarded motion area. '
            'YOLO person detection triggers operation and is not a safety-rated protective device.')
        trigger_note.setObjectName('secondary')
        trigger_note.setWordWrap(True)
        robot_outer.addWidget(trigger_note)
        robot_layout = QHBoxLayout()
        robot_outer.addLayout(robot_layout)
        self.arm_button = QPushButton('Arm Robot')
        self.disarm_button = QPushButton('Disarm / Finish Transfer')
        self.robot_status = QLabel('Disarmed')
        self.robot_status.setWordWrap(True)
        self.arm_button.clicked.connect(self.arm_robot)
        self.disarm_button.clicked.connect(self.disarm_robot)
        robot_layout.addWidget(self.arm_button)
        robot_layout.addWidget(self.disarm_button)
        robot_layout.addWidget(self.robot_status, 1)
        videos = QHBoxLayout()
        videos.setSpacing(9)
        self.original = CameraTile('Original camera', 'A')
        self.annotated = CameraTile('YOLO detections', 'B')
        self.video_tiles = (self.original, self.annotated)
        for i, tile in enumerate(self.video_tiles):
            tile.expand_requested.connect(lambda index=i: self.toggle_view(index))
            videos.addWidget(tile, 1)
        self.expanded_view = None
        layout.addLayout(videos, 1)
        self.footer = QBoxLayout(QBoxLayout.Direction.TopToBottom)
        self.footer.setSpacing(8)
        self.footer.addLayout(stats)
        self.footer.addWidget(robot_panel, 1)
        layout.addLayout(self.footer)
        for key, callback in [('1', lambda: self.set_view(None)), ('2', lambda: self.set_view(0)), ('3', lambda: self.set_view(1)), ('F', self.showFullScreen), ('Esc', self.showMaximized)]:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(callback)
        self.status_label = QLabel('Ready')
        self.status_label.setWordWrap(True)
        self.status_label.setObjectName('status')
        layout.addWidget(self.status_label)
        self.set_running(False)
        self.disarm_button.setEnabled(False)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(30)
        self.start_button.setObjectName('primary')
        self.arm_button.setObjectName('primary')
        self.disarm_button.setObjectName('danger')
        self.update_chips()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        wide = event.size().width() >= 1240
        self.footer.setDirection(QBoxLayout.Direction.LeftToRight if wide else QBoxLayout.Direction.TopToBottom)

    def set_view(self, index):
        self.expanded_view = index
        for i, tile in enumerate(self.video_tiles):
            tile.setVisible(index is None or i == index)
            tile.set_expanded(index == i)

    def toggle_view(self, index):
        self.set_view(None if self.expanded_view == index else index)

    def create_metric(self, layout, name, unit='', decimals=0):
        card = KpiCard(name, unit=unit, decimals=decimals, max_digit_px=45)
        card.setMaximumSize(148, 94)
        card.layout().setContentsMargins(10, 6, 10, 6)
        card.secondary.hide()
        layout.addWidget(card)
        return card

    def update_chips(self):
        live = self.last_display is not None and time.monotonic() - self.last_display < 1.5 and self.worker is not None
        camera = 'LIVE' if live else ('WAITING / STALE' if self.worker is not None else 'IDLE')
        robot = 'ARMED' if self.robot is not None else 'DISARMED'
        if self.robot_status.text().startswith('Robot fault'):
            robot = 'FAULT'
        elif self.robot is not None and self.robot.isInterruptionRequested():
            robot = 'DISARMING'
        camera_state = 'good' if live else 'stale' if self.worker is not None else 'neutral'
        self.camera_chip.display(camera_state, camera)
        self.yolo_chip.display(camera_state, 'LIVE' if live else 'IDLE / STALE')
        robot_state = 'bad' if robot == 'FAULT' else 'warning' if self.robot is not None else 'neutral'
        self.robot_chip.display(robot_state, robot)

    def browse_model(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Select model', '', 'YOLO weights (*.pt)')
        if path:
            self.model.setCurrentText(path)

    def set_running(self, running):
        self.start_button.setEnabled(not running and self.robot is None)
        self.arm_confirm.setEnabled(running and self.robot is None)
        if not running or self.robot is not None:
            self.arm_confirm.setChecked(False)
        self.update_arm_button()
        self.stop_button.setEnabled(running)
        self.settings_button.setEnabled(running)
        for widget in [self.camera, self.model, self.browse, self.resolution, self.capture_fps]:
            widget.setEnabled(not running)

    def start_camera(self):
        if self.worker is not None:
            return
        model = self.model.currentText().strip()
        if not model:
            QMessageBox.warning(self, 'Model', 'Select a detection model first.')
            return
        w, h = self.resolution.currentData()
        self.worker = CameraThread(self.camera.currentData(), model, w, h,
                                   self.capture_fps.currentData(), self.confidence.value()/100, self.presence)
        self.worker.status.connect(self.status_label.setText)
        self.worker.error.connect(self.show_error)
        self.worker.finished.connect(self.finished)
        self.set_running(True)
        self.arm_confirm.setEnabled(False)
        self.worker.start()

    def update_arm_button(self, *_):
        self.arm_button.setEnabled(
            self.worker is not None and self.robot is None
            and self.arm_confirm.isEnabled() and self.arm_confirm.isChecked()
            and not self.worker.isInterruptionRequested())

    def arm_robot(self):
        if (self.worker is None or self.robot is not None
                or not self.arm_confirm.isChecked()
                or self.worker.isInterruptionRequested()):
            return
        self.arm_confirm.setChecked(False)
        self.arm_confirm.setEnabled(False)
        self.robot = RobotThread(self.presence)
        self.robot.status.connect(self.robot_status.setText)
        self.robot.error.connect(self.robot_error)
        self.robot.finished.connect(self.robot_finished)
        self.arm_button.setEnabled(False)
        self.disarm_button.setEnabled(True)
        self.robot.start()

    def disarm_robot(self):
        if self.robot is not None:
            self.robot.requestInterruption()
            self.disarm_button.setEnabled(False)
            self.robot_status.setText('Disarming | finishing active transfer if any')

    def robot_error(self, message):
        print(message, file=sys.stderr, flush=True)
        self.robot_status.setText(message)

    def robot_finished(self):
        if self.robot is not None:
            self.robot.deleteLater()
            self.robot = None
        self.disarm_button.setEnabled(False)
        self.set_running(self.worker is not None and not self.worker.isInterruptionRequested())

    def camera_settings(self):
        if self.worker is not None:
            self.disarm_robot()
            self.presence.reset()
            self.arm_confirm.setChecked(False)
            self.arm_confirm.setEnabled(False)
            self.worker.open_settings()

    def change_confidence(self, value):
        self.confidence_text.setText(f'{value/100:.2f}')
        if self.worker is not None:
            self.worker.set_confidence(value/100)

    def stop_camera(self):
        self.disarm_robot()
        self.presence.reset()
        self.arm_confirm.setChecked(False)
        self.arm_confirm.setEnabled(False)
        self.arm_button.setEnabled(False)
        if self.worker is not None:
            self.worker.requestInterruption()
            self.stop_button.setEnabled(False)
            self.settings_button.setEnabled(False)
            self.status_label.setText('Stopping... Close the native settings dialog if open.')

    def show_error(self, message):
        print(f'Camera / YOLO error: {message}', file=sys.stderr, flush=True)
        self.status_label.setText(f'Camera / YOLO error: {message}')

    def finished(self):
        self.disarm_robot()
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None
        self.set_running(False)
        self.last_display = None
        self.original.reset()
        self.annotated.reset()
        self.latency_history.clear()
        for card in (self.fps_label, self.count_label, self.person_label):
            card.set_value(None, state='neutral')

    def refresh(self):
        self.update_chips()
        if self.worker is None:
            return
        data = self.worker.take_frame()
        if data is None:
            if self.last_display is not None and time.monotonic() - self.last_display >= 1.5:
                self.original.reset()
                self.annotated.reset()
                for label in (self.fps_label, self.count_label, self.person_label):
                    label.set_quality('stale')
                self.latency_history.append(None)
                self.last_display = None
            return
        self.last_display = time.monotonic()
        original, annotated, fps, latency, count, person_count = data
        if self.robot is None and not self.worker.isInterruptionRequested() and not self.worker.settings_requested.is_set():
            self.arm_confirm.setEnabled(True)
        self.person_label.set_value(person_count, state='good')
        self.original.display(original)
        self.annotated.display(annotated)
        self.fps_label.set_value(fps, state='good')
        self.latency_history.append(latency)
        self.count_label.set_value(count, state='good')

    def closeEvent(self, event):
        self.disarm_robot()
        if self.robot is not None:
            self.stop_camera()
            event.ignore()
            return
        if self.worker is not None:
            self.stop_camera()
            if not self.worker.wait(1000):
                event.ignore()
                return
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    settings = QSettings('Open AI Engineering', 'Robot Vision Studio')
    select_theme(load_theme_setting(settings))
    apply_theme(app)
    window = MainWindow(settings)
    window.show()
    sys.exit(app.exec())
