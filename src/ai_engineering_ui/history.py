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

    def __init__(self, quantity, unit='', samples=100, parent=None):
        super().__init__(parent)
        if samples < 2:
            raise ValueError('samples must be at least 2')
        self.samples = deque(maxlen=samples)
        self.paused = False
        main = QtWidgets.QVBoxLayout(self)
        main.setContentsMargins(4, 6, 12, 4)
        self.plot = pg.PlotWidget(axisItems={'bottom': SamplesAgoAxis('bottom')})
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.showGrid(x=False, y=True, alpha=0.10)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.setXRange(1 - samples, 0, padding=0.01)
        self.plot.enableAutoRange(x=False, y=True)
        self.plot.setLabel('left', quantity, units=unit or None)
        self.plot.setLabel('bottom', 'Samples ago')
        self.line = self.plot.plot(connect='finite')
        self.line.setFillLevel(0)
        self.mean_line = pg.InfiniteLine(angle=0, label='mean {value:.2f}',
                                         labelOpts={'position': 0.985, 'anchors': [(1, 1), (1, 1)]})
        self.plot.addItem(self.mean_line, ignoreBounds=True)
        self.mean_line.hide()
        main.addWidget(self.plot, stretch=1)
        self.refresh_theme()

    def refresh_theme(self):
        self.plot.setBackground(COLORS['surface'])
        for name in ('left', 'bottom'):
            axis = self.plot.getAxis(name)
            axis.setPen(pg.mkPen(COLORS['border_strong']))
            axis.setTextPen(pg.mkPen(COLORS['secondary']))
            axis.setTickFont(ui_font(11))
        self.line.setPen(pg.mkPen(COLORS['accent'], width=2))
        self.line.setBrush(_fade_brush(COLORS['accent']))
        self.mean_line.setPen(pg.mkPen(COLORS['secondary'], style=QtCore.Qt.PenStyle.DashLine))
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
        self.line.setData(np.arange(1 - len(values), 1), values, connect='finite')
        valid = values[np.isfinite(values)]
        self.mean_line.setVisible(bool(valid.size))
        if valid.size:
            self.mean_line.setValue(float(valid.mean()))
