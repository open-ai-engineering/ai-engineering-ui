"""Presentation widgets extracted from Stereo Vision Studio."""

from __future__ import annotations

from PySide6 import QtCore, QtGui, QtWidgets

from .seven_segment import SevenSegmentDisplay
from .theme import COLORS, STATE_COLORS, STATE_MARKS, STATE_WORDS, display_font, numeric_font, tint, ui_font


def set_state(widget, state):
    """Repolish QSS only when a semantic status changes."""
    if widget.property('state') == state:
        return
    widget.setProperty('state', state)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def overline(text, parent=None, size=11):
    label = QtWidgets.QLabel(text, parent)
    label.setObjectName('overline')
    label.setFont(display_font(size))
    return label


class StatusPill(QtWidgets.QAbstractButton):
    """App-bar status pill: state mark + title + short message.

    State is carried by the mark shape and the message text as well as by
    colour. Details live in the tooltip so the pill stays short and its width
    does not jitter as values change.
    """
    def __init__(self, label: str, parent=None, min_width=150):
        super().__init__(parent)
        self.title = label
        self.state = 'neutral'
        self.message = 'Waiting'
        self._min_width = min_width
        self._clickable = False
        self._title_font = display_font(11)
        self._message_font = ui_font(13, QtGui.QFont.Weight.DemiBold)
        self.setText(f'{label}: {self.message}')
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Fixed,
                           QtWidgets.QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_Hover, True)

    def set_clickable(self, clickable=True):
        self._clickable = clickable
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor if clickable
                       else QtCore.Qt.CursorShape.ArrowCursor)

    def display(self, state: str, message: str, detail: str | None = None):
        changed = (state, message) != (self.state, self.message)
        self.state, self.message = state, message
        text = f'{self.title}: {message}'
        if self.text() != text:
            self.setText(text)
        if detail is not None and detail != self.toolTip():
            self.setToolTip(detail)
        if changed:
            self.updateGeometry()
            self.update()

    def sizeHint(self):
        title_w = QtGui.QFontMetrics(self._title_font).horizontalAdvance(self.title.upper())
        message_w = QtGui.QFontMetrics(self._message_font).horizontalAdvance(self.message)
        return QtCore.QSize(max(self._min_width, 28 + title_w + 8 + message_w + 14), 30)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        rect = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = rect.height() / 2
        color = QtGui.QColor(STATE_COLORS.get(self.state, COLORS['neutral']))
        neutral = self.state == 'neutral'
        hovered = self._clickable and self.underMouse()
        p.setPen(QtGui.QPen(QtGui.QColor(COLORS['border']) if neutral else tint(color, 110), 1))
        p.setBrush(QtGui.QColor(COLORS['hover'] if hovered else COLORS['raised']))
        p.drawRoundedRect(rect, radius, radius)
        if not neutral:
            p.setPen(QtCore.Qt.PenStyle.NoPen)
            p.setBrush(tint(color, 30))
            p.drawRoundedRect(rect, radius, radius)
        self._paint_mark(p, 15.0, rect.center().y(), color)
        title = self.title.upper()
        x = 27.0
        p.setFont(self._title_font)
        p.setPen(QtGui.QColor(COLORS['secondary']))
        title_w = QtGui.QFontMetrics(self._title_font).horizontalAdvance(title)
        p.drawText(QtCore.QRectF(x, 0, title_w + 4, self.height()),
                   QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft, title)
        x += title_w + 8
        p.setFont(self._message_font)
        p.setPen(QtGui.QColor(COLORS['text']))
        room = max(10, int(self.width() - x - 12))
        message = QtGui.QFontMetrics(self._message_font).elidedText(
            self.message, QtCore.Qt.TextElideMode.ElideRight, room)
        p.drawText(QtCore.QRectF(x, 0, room, self.height()),
                   QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft, message)
        p.end()

    def _paint_mark(self, p, cx, cy, color):
        p.save()
        if self.state == 'good':
            p.setPen(QtCore.Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawEllipse(QtCore.QPointF(cx, cy), 4, 4)
        elif self.state == 'warning':
            p.setPen(QtCore.Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(cx, cy - 4.5), QtCore.QPointF(cx + 5, cy + 4),
                                           QtCore.QPointF(cx - 5, cy + 4)]))
        elif self.state == 'bad':
            pen = QtGui.QPen(color, 2.2)
            pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawLine(QtCore.QPointF(cx - 3.5, cy - 3.5), QtCore.QPointF(cx + 3.5, cy + 3.5))
            p.drawLine(QtCore.QPointF(cx + 3.5, cy - 3.5), QtCore.QPointF(cx - 3.5, cy + 3.5))
        elif self.state == 'info':
            p.setPen(QtCore.Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(cx, cy - 4.5), QtCore.QPointF(cx + 4.5, cy),
                                           QtCore.QPointF(cx, cy + 4.5), QtCore.QPointF(cx - 4.5, cy)]))
        else:
            p.setPen(QtGui.QPen(color, 1.6))
            p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            p.drawEllipse(QtCore.QPointF(cx, cy), 3.5, 3.5)
        p.restore()


class CheckBox(QtWidgets.QCheckBox):
    """A Qt checkbox with an explicit check mark using the active theme."""

    def paintEvent(self, event):
        super().paintEvent(event)
        option = QtWidgets.QStyleOptionButton()
        self.initStyleOption(option)
        element = QtWidgets.QStyle.SubElement.SE_CheckBoxIndicator
        indicator = QtCore.QRectF(self.style().subElementRect(element, option, self))
        indicator.adjust(0.75, 0.75, -0.75, -0.75)
        checked = self.checkState() == QtCore.Qt.CheckState.Checked
        partial = self.checkState() == QtCore.Qt.CheckState.PartiallyChecked
        active = checked or partial
        enabled = self.isEnabled()
        fill = COLORS['accent'] if active and enabled else COLORS['surface']
        outline = COLORS['accent'] if active and enabled else COLORS['neutral']
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtGui.QPen(QtGui.QColor(outline), 1.25))
        painter.setBrush(QtGui.QColor(fill))
        painter.drawRoundedRect(indicator, 2, 2)
        if active:
            ink = COLORS['on_accent'] if enabled else COLORS['muted']
            pen = QtGui.QPen(QtGui.QColor(ink), 1.8)
            pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(QtCore.Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            x, y = indicator.center().x(), indicator.center().y()
            if checked:
                painter.drawPolyline(QtGui.QPolygonF([
                    QtCore.QPointF(x - 3.5, y),
                    QtCore.QPointF(x - 1, y + 2.5),
                    QtCore.QPointF(x + 3.5, y - 2.5),
                ]))
            else:
                painter.drawLine(QtCore.QPointF(x - 3, y), QtCore.QPointF(x + 3, y))
        painter.end()


class ToggleSwitch(QtWidgets.QCheckBox):
    """A QCheckBox drawn as an on/off switch (same signals and API)."""

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)

    def sizeHint(self):
        metrics = self.fontMetrics()
        return QtCore.QSize(50 + metrics.horizontalAdvance(self.text()), max(24, metrics.height() + 6))

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        on = self.isChecked()
        enabled = self.isEnabled()
        track = QtCore.QRectF(0.5, (self.height() - 20) / 2 + 0.5, 38, 20)
        p.setPen(QtCore.Qt.PenStyle.NoPen if on else QtGui.QPen(QtGui.QColor(COLORS["border_strong"]), 1))
        if on:
            p.setBrush(QtGui.QColor(COLORS["accent"] if enabled else COLORS["border_strong"]))
        else:
            p.setBrush(QtGui.QColor(COLORS["raised"]))
        p.drawRoundedRect(track, 10, 10)
        knob_x = track.right() - 17 if on else track.left() + 3
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor(COLORS["on_accent"] if on else
                                (COLORS["secondary"] if enabled else COLORS["border_strong"])))
        p.drawEllipse(QtCore.QRectF(knob_x, track.top() + 3, 14, 14))
        p.setPen(QtGui.QColor(COLORS["text"] if enabled else COLORS["muted"]))
        p.setFont(self.font())
        p.drawText(QtCore.QRectF(50, 0, self.width() - 50, self.height()),
                   QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft, self.text())
        p.end()


class SegmentedControl(QtWidgets.QFrame):
    """Exclusive option selector used for tabs, view modes and sample windows."""
    selected = QtCore.Signal(str)
    def __init__(self, options=(), parent=None):
        super().__init__(parent)
        self.setObjectName('segmented')
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        self.group = QtWidgets.QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons = {}
        self.current = None
        for key, text, tooltip in options:
            button = QtWidgets.QPushButton(text)
            button.setObjectName('segment')
            button.setCheckable(True)
            button.setToolTip(tooltip)
            button.setFont(ui_font(12, QtGui.QFont.Weight.DemiBold))
            button.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
            # Never squeeze a label below its text width.
            button.setSizePolicy(QtWidgets.QSizePolicy.Policy.Minimum,
                                 QtWidgets.QSizePolicy.Policy.Fixed)
            self.group.addButton(button)
            self.buttons[key] = button
            layout.addWidget(button)
            button.clicked.connect(lambda checked=False, k=key: self.select(k))
        if self.buttons:
            self.select(next(iter(self.buttons)), emit=False)

    def select(self, key: str, emit=True):
        if key not in self.buttons:
            return
        self.current = key
        if not self.buttons[key].isChecked():
            self.buttons[key].setChecked(True)
        if emit:
            self.selected.emit(key)

    def clear_selection(self):
        """Show no option as selected (e.g. a custom mix that matches no preset)."""
        self.current = None
        self.group.setExclusive(False)
        for button in self.buttons.values():
            button.setChecked(False)
        self.group.setExclusive(True)


class MetricField(QtWidgets.QWidget):
    """Overline label above a monospaced value."""
    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        box = QtWidgets.QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(2)
        self.name = QtWidgets.QLabel(label)
        self.name.setObjectName('metricLabel')
        self.name.setFont(display_font(10.5))
        self.value = QtWidgets.QLabel('—')
        self.value.setObjectName('metricValue')
        self.value.setFont(numeric_font(14))
        self.value.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse)
        box.addWidget(self.name)
        box.addWidget(self.value)

    def update_value(self, text: str, state: str | None = None):
        if self.value.text() != text:
            self.value.setText(text)
        if state is not None:
            set_state(self.value, state)


class KpiCard(QtWidgets.QFrame):
    """Metric tile: overline title, state badge, seven-segment reading, context line."""
    def __init__(self, title: str, subtitle: str = '', led_color=None, parent=None,
                 help_text: str | None = None, max_digit_px: int = 64, *, unit=None, decimals=0, badge_help=None):
        super().__init__(parent)
        self.setObjectName('kpiCard')
        self.state = None
        self._led_color = led_color
        self.unit = unit
        self.decimals = decimals
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(2)
        header = QtWidgets.QHBoxLayout()
        header.setSpacing(6)
        self.name = overline(title)
        self.badge = QtWidgets.QPushButton()
        self.badge.setObjectName('stateBadge')
        self.badge.setFont(display_font(11))
        self.badge.setFlat(True)
        self.badge.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.badge.setEnabled(bool(badge_help))
        if badge_help:
            self.badge.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
            self.badge.setToolTip(badge_help)
        self.badge_clicked = self.badge.clicked
        header.addWidget(self.name)
        header.addStretch()
        header.addWidget(self.badge)
        layout.addLayout(header)
        self.readout = SevenSegmentDisplay(title, led_color or COLORS['neutral'], show_title=False)
        # Digits grow with the card up to a readable cap, then stay put.
        self.readout.max_scale = max_digit_px / 70.0
        layout.addWidget(self.readout, 1)
        self.secondary = QtWidgets.QLabel(subtitle)
        self.secondary.setObjectName('caption')
        self.secondary.setFont(ui_font(12))
        layout.addWidget(self.secondary)
        if help_text:
            self.setToolTip(help_text)
        self.set_value(None, state='neutral')

    def set_value(self, value=None, secondary=None, state=None):
        if self.unit is None:
            self.readout.set_milliseconds(value)
        else:
            self.readout.set_value(value, self.unit, self.decimals)
        if state is not None:
            self.set_quality(state)
        if secondary is not None and secondary != self.secondary.text():
            self.secondary.setText(secondary)

    def set_quality(self, state: str):
        self.state = state
        self.refresh_theme()
        self.badge.setText(f'{STATE_MARKS.get(state, "○")} {STATE_WORDS.get(state, "")}')
        set_state(self.badge, state)

    def refresh_theme(self):
        neutral = self._led_color or COLORS['neutral']
        color = neutral if self.state == 'neutral' else STATE_COLORS.get(self.state, neutral)
        self.readout.set_color(color)
        self.readout.update()


class StateOverlay(QtWidgets.QFrame):
    """Centred card over the video for the waiting / stalled / no-signal states."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('overlayCard')
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(18, 14, 24, 14)
        row.setSpacing(14)
        self.mark = QtWidgets.QLabel('○')
        self.mark.setObjectName('overlayMark')
        self.mark.setFont(ui_font(26, QtGui.QFont.Weight.DemiBold))
        text = QtWidgets.QVBoxLayout()
        text.setSpacing(2)
        self.title = QtWidgets.QLabel()
        self.title.setObjectName('overlayTitle')
        self.title.setFont(ui_font(16, QtGui.QFont.Weight.DemiBold))
        self.subtitle = QtWidgets.QLabel()
        self.subtitle.setObjectName('overlaySubtitle')
        self.subtitle.setFont(ui_font(12))
        text.addWidget(self.title)
        text.addWidget(self.subtitle)
        row.addWidget(self.mark)
        row.addLayout(text)

    def show_state(self, state, mark, title, subtitle):
        if self.mark.text() != mark:
            self.mark.setText(mark)
        if self.title.text() != title:
            self.title.setText(title)
        if self.subtitle.text() != subtitle:
            self.subtitle.setText(subtitle)
        set_state(self.mark, state)
        if not self.isVisibleTo(self.parentWidget()):
            self.show()


class DiagnosticsContainer(QtWidgets.QWidget):
    """Scrollable host for application-supplied diagnostic widgets."""
    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll)
        self.contents = QtWidgets.QWidget()
        scroll.setWidget(self.contents)
        layout = self.body = QtWidgets.QVBoxLayout(self.contents)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)

    def add_widget(self, widget):
        self.body.addWidget(widget)


StatusChip = StatusPill
