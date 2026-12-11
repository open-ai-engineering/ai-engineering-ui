"""Offline gallery for the shared engineering widgets."""

import argparse
import math

from PySide6 import QtCore, QtGui, QtWidgets

from . import (
    ApplicationHeader, CameraTile, DiagnosticsContainer, HistoryChart, KpiCard,
    MetricField, SegmentedControl, SevenSegmentDisplay, StatusPill, ThemeSelector, ToggleSwitch, icon,
)
from .theme import COLORS, apply_theme, load_theme_setting, select_theme


class Gallery(QtWidgets.QMainWindow):
    def __init__(self, settings):
        super().__init__()
        self.setWindowTitle('Open AI Engineering Widget Gallery')
        self.resize(1160, 910)
        outer = QtWidgets.QWidget()
        stack = QtWidgets.QVBoxLayout(outer)
        stack.setContentsMargins(0, 0, 0, 0)
        self.setCentralWidget(outer)
        self.header = ApplicationHeader('Widget Gallery')
        stack.addWidget(self.header)
        self.header.add_action(ThemeSelector(settings))
        self.fullscreen = QtWidgets.QToolButton()
        self.fullscreen.clicked.connect(self.toggle_fullscreen)
        self.header.add_action(self.fullscreen)
        for key, callback in [('F11', self.toggle_fullscreen), ('Escape', self.showNormal)]:
            shortcut = QtGui.QShortcut(QtGui.QKeySequence(key), self)
            shortcut.activated.connect(callback)
        self.scroll = scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        stack.addWidget(scroll, 1)
        self.content = QtWidgets.QWidget()
        scroll.setWidget(self.content)
        body = QtWidgets.QVBoxLayout(self.content)
        body.setContentsMargins(12, 4, 12, 12)
        states = ('good', 'warning', 'bad', 'info', 'neutral', 'stale')
        self.state_grid = QtWidgets.QGridLayout()
        self.pills = []
        for state, message in zip(
                states, ('Live', 'Degraded', 'Fault', 'Simulated', 'Waiting', 'Stale'), strict=True):
            pill = StatusPill('Signal', min_width=112)
            pill.display(state, message)
            self.pills.append(pill)
        body.addLayout(self.state_grid)
        options = [('both', 'Both views', 'Show both views'), ('0', 'Original', 'Show original'),
                   ('1', 'Annotated', 'Show annotations')]
        self.views = SegmentedControl(options)
        self.views.selected.connect(self.select_view)
        body.addWidget(self.views)
        self.camera_row = QtWidgets.QBoxLayout(QtWidgets.QBoxLayout.Direction.LeftToRight)
        self.tiles = [CameraTile('Original camera', 'A'), CameraTile('Synthetic annotations', 'B')]
        for i, tile in enumerate(self.tiles):
            tile.setMinimumHeight(188)
            tile.expand_requested.connect(lambda index=i: self.expand_view(index))
            self.camera_row.addWidget(tile, 1)
        body.addLayout(self.camera_row, 1)
        self.kpi_grid = QtWidgets.QGridLayout()
        specs = [('Processing', 'FPS', 1), ('Inference', 'ms', 1), ('Elapsed', 's', 1),
                 ('Distance', 'mm', 1), ('Angle', '°', 1), ('Utilization', '%', 0),
                 ('Temperature', '°C', 1), ('Objects', '', 0), ('Flow', 'L/min', 2)]
        self.cards = [KpiCard(label, unit=unit, decimals=decimals) for label, unit, decimals in specs]
        body.addLayout(self.kpi_grid)
        self.chart = HistoryChart('Processing', 'FPS')
        self.chart.setMinimumHeight(208)
        for frame in range(-45, 0):
            self.chart.append(27 + 3 * math.sin(frame / 12))
        self.details_row = QtWidgets.QBoxLayout(QtWidgets.QBoxLayout.Direction.LeftToRight)
        chart_panel = QtWidgets.QVBoxLayout()
        chart_panel.addWidget(self.chart, 1)
        pause = ToggleSwitch('Pause history')
        pause.toggled.connect(self.chart.set_paused)
        chart_panel.addWidget(pause)
        self.details_row.addLayout(chart_panel, 3)
        diagnostics = DiagnosticsContainer()
        diagnostics.setMinimumHeight(150)
        self.tick_field = MetricField('SYNTHETIC FRAME')
        diagnostics.add_widget(self.tick_field)
        timing = SevenSegmentDisplay('Legacy timing readout')
        timing.set_milliseconds(1250)
        diagnostics.add_widget(timing)
        self.details_row.addWidget(diagnostics, 1)
        body.addLayout(self.details_row)
        self.frame = 0
        self._columns = 0
        self.refresh_theme()
        self.update_layout(self.width(), self.height())
        self.timer = QtCore.QTimer(self, interval=130)
        self.timer.timeout.connect(self.tick)
        self.tick()
        self.timer.start()

    def refresh_theme(self):
        full = self.isFullScreen()
        self.fullscreen.setIcon(icon('exit_fullscreen' if full else 'fullscreen', COLORS['secondary']))
        self.fullscreen.setToolTip('Exit fullscreen (F11)' if full else 'Fullscreen (F11)')

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QtCore.QEvent.Type.WindowStateChange:
            self.refresh_theme()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_layout(event.size().width(), event.size().height())

    def update_layout(self, width, height):
        self.header.set_compact(width < 560)
        columns = 5 if width >= 1200 else 3 if width >= 700 else 2
        compact = width >= 1200 and height < 800
        for tile in self.tiles:
            tile.setMinimumHeight(145 if compact else 188)
        self.chart.setMinimumHeight(150 if compact else 208)
        self.details_row.setDirection(QtWidgets.QBoxLayout.Direction.LeftToRight if width >= 960
                                      else QtWidgets.QBoxLayout.Direction.TopToBottom)
        self.camera_row.setDirection(QtWidgets.QBoxLayout.Direction.LeftToRight if width >= 700
                                     else QtWidgets.QBoxLayout.Direction.TopToBottom)
        if columns != self._columns:
            self._columns = columns
            pill_columns = 6 if columns == 5 else columns
            for index, pill in enumerate(self.pills):
                self.state_grid.removeWidget(pill)
                self.state_grid.addWidget(pill, index // pill_columns, index % pill_columns)
            for index, card in enumerate(self.cards):
                self.kpi_grid.removeWidget(card)
                self.kpi_grid.addWidget(card, index // columns, index % columns)

    def expand_view(self, index):
        self.views.select('both' if self.views.current == str(index) else str(index))

    def select_view(self, key):
        for i, tile in enumerate(self.tiles):
            tile.setVisible(key in ('both', str(i)))
            tile.set_expanded(key == str(i))

    def tick(self):
        self.frame += 1
        wave = math.sin(self.frame / 12)
        values = (27 + wave * 3, 38 - 8 * wave, self.frame * .13, 345 + wave * 80,
                  22 * wave, 78 + wave * 18, 52 + wave * 3, self.frame, .08 + wave * .02)
        for i, (card, value) in enumerate(zip(self.cards, values, strict=True)):
            missing = i == 8 and self.frame % 45 < 6
            stale = i == 7 and self.frame % 45 in range(15, 24)
            if stale:
                card.set_quality('stale')
            else:
                card.set_value(None if missing else value, state='neutral' if missing else 'good')
        self.chart.append(values[0])
        self.tick_field.update_value(f'{self.frame:06}', 'info')
        for i, tile in enumerate(self.tiles):
            tile.display(synthetic_image(self.frame, bool(i)))


def synthetic_image(frame, annotated):
    image = QtGui.QImage(640, 360, QtGui.QImage.Format.Format_RGB32)
    image.fill(QtGui.QColor('#15232D'))
    painter = QtGui.QPainter(image)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.fillRect(0, 82, 640, 196, QtGui.QColor('#244B47'))
    painter.setPen(QtGui.QPen(QtGui.QColor('#39716B'), 2))
    for x in range(-40, 660, 40):
        offset = frame * 3 % 40
        painter.drawLine(x + offset, 83, x + offset, 276)
    for i in range(3):
        x = (frame * 3 + i * 213) % 720 - 56
        y = 115 + i * 33
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor('#B58C5C'))
        painter.drawRoundedRect(x, y, 68, 45, 8, 8)
        if annotated:
            painter.setPen(QtGui.QPen(QtGui.QColor('#FFB547'), 2))
            painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            painter.drawRect(x - 3, y - 3, 74, 51)
            painter.drawText(x, y - 8, 'Sample')
    painter.end()
    return image


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke-test', action='store_true', help='Render one frame and exit')
    args = parser.parse_args(argv)
    app = QtWidgets.QApplication(['ai-engineering-ui-gallery'])
    settings = QtCore.QSettings('Open AI Engineering', 'Widget Gallery')
    select_theme(load_theme_setting(settings))
    apply_theme(app)
    gallery = Gallery(settings)
    gallery.show()
    if args.smoke_test:
        app.processEvents()
        return int(gallery.grab().isNull())
    return app.exec()


if __name__ == '__main__':
    raise SystemExit(main())
