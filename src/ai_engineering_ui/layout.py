"""Application chrome extracted and adapted from Stereo Vision Studio."""

from PySide6 import QtCore, QtGui, QtWidgets

from . import theme
from .icons import icon, pixmap
from .theme import COLORS, display_font, ui_font
from .widgets import StateOverlay


class ApplicationHeader(QtWidgets.QFrame):
    """Studio branding and a row of application-supplied actions."""

    def __init__(self, title, caption='AI Engineering', parent=None):
        super().__init__(parent)
        self.setObjectName('appBar')
        self.setFixedHeight(56)
        self.row = QtWidgets.QHBoxLayout(self)
        self.row.setContentsMargins(16, 0, 12, 0)
        self.row.setSpacing(8)
        self.logo = QtWidgets.QLabel()
        self.logo.setToolTip(f'{title} · {caption}')
        self.brand_text = QtWidgets.QWidget()
        brand = QtWidgets.QVBoxLayout(self.brand_text)
        brand.setSpacing(0)
        brand.setContentsMargins(4, 0, 0, 0)
        title_label = QtWidgets.QLabel(title)
        title_label.setObjectName('brandTitle')
        title_label.setFont(ui_font(16, QtGui.QFont.Weight.DemiBold))
        caption_label = QtWidgets.QLabel(caption)
        caption_label.setObjectName('brandCaption')
        caption_label.setFont(display_font(10))
        brand.addStretch()
        brand.addWidget(title_label)
        brand.addWidget(caption_label)
        brand.addStretch()
        self.row.addWidget(self.logo)
        self.row.addWidget(self.brand_text)
        self.row.addStretch()
        self.refresh_theme()

    def add_action(self, widget):
        self.row.addWidget(widget)

    def set_compact(self, compact):
        self.brand_text.setVisible(not compact)

    def refresh_theme(self):
        self.logo.setPixmap(pixmap('logo', COLORS['accent'], 26))


class ThemeSelector(QtWidgets.QComboBox):
    """Apply and persist the UI theme within the host application's settings."""

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setAccessibleName('Colour theme')
        self.setToolTip('Colour theme')
        for key, entry in theme.THEMES.items():
            self.addItem(entry['name'], key)
        self.setCurrentIndex(self.findData(theme.load_theme_setting(settings)))
        self.currentIndexChanged.connect(self._select)

    def _select(self, index):
        key = self.itemData(index)
        theme.save_theme_setting(self.settings, key)
        theme.select_theme(key)
        app = QtWidgets.QApplication.instance()
        theme.apply_theme(app)
        for widget in app.allWidgets():
            if isinstance(widget, ThemeSelector):
                with QtCore.QSignalBlocker(widget):
                    widget.setCurrentIndex(widget.findData(key))
            refresh = getattr(widget, 'refresh_theme', None)
            if refresh is not None:
                refresh()
            widget.update()


class CameraTile(QtWidgets.QFrame):
    """Aspect-preserving QImage surface with shared camera header and view controls."""

    expand_requested = QtCore.Signal()

    def __init__(self, title, badge='', parent=None):
        super().__init__(parent)
        self.setObjectName('cameraTile')
        self._expanded = False
        self._image = QtGui.QPixmap()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        self.header = QtWidgets.QFrame()
        self.header.setObjectName('tileHeader')
        self.header.setFixedHeight(36)
        hdr = QtWidgets.QHBoxLayout(self.header)
        hdr.setContentsMargins(12, 0, 8, 0)
        hdr.setSpacing(8)
        if badge:
            side = QtWidgets.QLabel(badge)
            side.setObjectName('sideBadge')
            side.setFont(ui_font(11, QtGui.QFont.Weight.Bold))
            hdr.addWidget(side)
        name = QtWidgets.QLabel(title)
        name.setObjectName('tileTitle')
        name.setFont(ui_font(14, QtGui.QFont.Weight.DemiBold))
        hdr.addWidget(name)
        hdr.addStretch()
        self.view_toggle = QtWidgets.QPushButton()
        self.view_toggle.setFont(ui_font(12, QtGui.QFont.Weight.DemiBold))
        self.view_toggle.setIconSize(QtCore.QSize(14, 14))
        self.view_toggle.setFixedHeight(28)
        self.view_toggle.setMinimumWidth(122)
        self.view_toggle.clicked.connect(self.expand_requested)
        hdr.addWidget(self.view_toggle)
        layout.addWidget(self.header)
        surface = QtWidgets.QWidget()
        video = QtWidgets.QGridLayout(surface)
        video.setContentsMargins(0, 0, 0, 0)
        self.picture = QtWidgets.QLabel()
        self.picture.setObjectName('cameraPicture')
        self.picture.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.picture.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,
                                   QtWidgets.QSizePolicy.Policy.Ignored)
        self.picture.setMinimumHeight(100)
        self.picture.installEventFilter(self)
        video.addWidget(self.picture, 0, 0)
        self.overlay = StateOverlay()
        video.addWidget(self.overlay, 0, 0, QtCore.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(surface, 1)
        self.reset()
        self.set_expanded(False)

    def set_expanded(self, expanded):
        self._expanded = expanded
        self.view_toggle.setText('Both views' if expanded else 'Expand view')
        self.refresh_theme()

    def refresh_theme(self):
        self.view_toggle.setIcon(icon('split' if self._expanded else 'expand', COLORS['secondary'], 14))
        self.picture.setStyleSheet(f'background: {COLORS["video"]};')

    def display(self, image):
        self._image = QtGui.QPixmap.fromImage(image)
        if self._image.isNull():
            self.reset()
            return
        self.overlay.hide()
        self._redraw()

    def reset(self):
        self._image = QtGui.QPixmap()
        self.picture.clear()
        self.overlay.show_state('info', '◌', 'Waiting for video', 'No camera signal')

    def eventFilter(self, watched, event):
        if watched is self.picture and event.type() == QtCore.QEvent.Type.Resize:
            self._redraw()
        return super().eventFilter(watched, event)

    def _redraw(self):
        if not self._image.isNull():
            self.picture.setPixmap(self._image.scaled(
                self.picture.size(), QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                QtCore.Qt.TransformationMode.SmoothTransformation))
