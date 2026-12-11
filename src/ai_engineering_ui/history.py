"""PyQtGraph history chart adapted from the Stereo Vision latency chart."""

from collections import deque
from math import isfinite

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore, QtGui, QtWidgets

from .theme import COLORS, tint, ui_font


class SamplesAgoAxis(pg.AxisItem):
    """Bottom axis: samples sit at x = -n, labelled as 'n samples ago' (whole frames)."""
    def tickSpacing(self, minVal, maxVal, size):
        levels = super().tickSpacing(minVal, maxVal, size)
        return [(max(1.0, spacing), offset) for spacing, offset in (levels[1:2] or levels[:1])]

    def tickStrings(self, values, scale, spacing):
        return [f'{abs(value):g}' for value in values]


def _fade_brush(color, top_alpha=70):
    """Area fill that fades from the line towards the baseline."""
    gradient = QtGui.QLinearGradient(0, 0, 0, 1)
    gradient.setCoordinateMode(QtGui.QGradient.CoordinateMode.ObjectBoundingMode)
    gradient.setColorAt(0.0, tint(color, 4))
    gradient.setColorAt(1.0, tint(color, top_alpha))
    return QtGui.QBrush(gradient)



class HistoryChart(QtWidgets.QWidget):
    """A bounded strip chart with gaps for invalid samples and a running mean."""

    def __init__(self, quantity, unit='', samples=100, parent=None, *, compact=False):
        super().__init__(parent)
        if samples < 2:
            raise ValueError('samples must be at least 2')
        self.samples = deque(maxlen=samples)
        self.paused = False
        main = QtWidgets.QVBoxLayout(self)
        main.setContentsMargins(4, 3 if compact else 6, 12, 4)
        main.setSpacing(2)
        self.empty_label = None
        self.mean_label = None
        self.unit = unit
        if compact:
            header = QtWidgets.QHBoxLayout()
            title = QtWidgets.QLabel(f'{quantity} ({unit})' if unit else quantity)
            title.setObjectName('overline')
            title.setFont(ui_font(12, QtGui.QFont.Weight.DemiBold))
            header.addWidget(title)
            header.addStretch()
            self.mean_label = QtWidgets.QLabel()
            self.mean_label.setObjectName('secondary')
            self.mean_label.setFont(ui_font(11))
            header.addWidget(self.mean_label)
            main.addLayout(header)
        self.plot = pg.PlotWidget(axisItems={'bottom': SamplesAgoAxis('bottom')})
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.showGrid(x=False, y=True, alpha=0.10)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.setXRange(1 - samples, 0, padding=0.01)
        self.plot.enableAutoRange(x=False, y=True)
        if compact:
            self.plot.getAxis('left').enableAutoSIPrefix(False)
            self.plot.getAxis('left').setWidth(46)
            self.plot.getAxis('left').setStyle(showValues=False)
            self.plot.getAxis('bottom').setStyle(showValues=False)
            self.plot.getAxis('bottom').setHeight(3)
        else:
            self.plot.setLabel('left', quantity, units=unit or None)
            self.plot.setLabel('bottom', 'Samples ago')
        self.line = self.plot.plot(connect='finite')
        self.line.setFillLevel(0)
        self.mean_line = pg.InfiniteLine(angle=0, label=None if compact else 'mean {value:.2f}',
                                         labelOpts={'position': 0.985, 'anchors': [(1, 1), (1, 1)]})
        self.plot.addItem(self.mean_line, ignoreBounds=True)
        self.mean_line.hide()
        if compact:
            plot_stack = QtWidgets.QStackedLayout()
            plot_stack.setStackingMode(QtWidgets.QStackedLayout.StackingMode.StackAll)
            plot_stack.addWidget(self.plot)
            self.empty_label = QtWidgets.QLabel('Waiting for samples')
            self.empty_label.setObjectName('secondary')
            self.empty_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            self.empty_label.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.empty_label.setFont(ui_font(12))
            plot_stack.addWidget(self.empty_label)
            plot_stack.setCurrentWidget(self.empty_label)
            main.addLayout(plot_stack, stretch=1)
        else:
            main.addWidget(self.plot, stretch=1)
        self.refresh_theme()
        self._render()

    def refresh_theme(self):
        self.plot.setBackground(COLORS['surface'])
        for name in ('left', 'bottom'):
            axis = self.plot.getAxis(name)
            axis.setPen(pg.mkPen(COLORS['border_strong']))
            axis.setTextPen(pg.mkPen(COLORS['secondary']))
            axis.setTickFont(ui_font(11))
        self.line.setPen(pg.mkPen(COLORS['accent'], width=2))
        self.line.setSymbolBrush(COLORS['accent'])
        self.line.setBrush(_fade_brush(COLORS['accent']))
        self.mean_line.setPen(pg.mkPen(COLORS['secondary'], style=QtCore.Qt.PenStyle.DashLine))
        if self.mean_label is None:
            self.mean_line.label.setColor(COLORS['secondary'])

    def append(self, value):
        self.samples.append(float(value) if value is not None and isfinite(value) else np.nan)
        if not self.paused:
            self._render()

    def clear(self):
        """Clear collected samples and reset the displayed trace."""
        self.samples.clear()
        self._render()

    def set_paused(self, paused):
        self.paused = paused
        if not paused:
            self._render()

    def _render(self):
        values = np.asarray(self.samples, dtype=float)
        valid = values[np.isfinite(values)]
        self.line.setData(np.arange(1 - len(values), 1), values, connect='finite',
                          symbol='o' if valid.size == 1 else None, symbolSize=5,
                          symbolBrush=COLORS['accent'], symbolPen=None)
        has_samples = bool(valid.size)
        if self.empty_label is not None and self.empty_label.isHidden() != has_samples:
            self.empty_label.setVisible(not has_samples)
            self.plot.getAxis('left').setStyle(showValues=has_samples)
        self.mean_line.setVisible(has_samples)
        if has_samples:
            mean = float(valid.mean())
            self.mean_line.setValue(mean)
            if self.mean_label is not None:
                self.mean_label.setText(f'Mean {mean:.2f} {self.unit}'.rstrip())
        elif self.mean_label is not None:
            self.mean_label.clear()
