import os

import pytest
from PySide6 import QtCore, QtGui, QtWidgets

from ai_engineering_ui import (
    ApplicationHeader, CameraTile, DiagnosticsContainer, HistoryChart, KpiCard, MetricField,
    SegmentedControl, SevenSegmentDisplay, StatusPill, ThemeSelector, ToggleSwitch,
    format_quantity, format_three_digits, icon,
)
from ai_engineering_ui import theme
from ai_engineering_ui.gallery import Gallery

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


@pytest.fixture(scope='session')
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def settings(tmp_path):
    return QtCore.QSettings(str(tmp_path / 'test.ini'), QtCore.QSettings.Format.IniFormat)


@pytest.mark.parametrize(('value', 'unit', 'precision', 'expected'), [
    (27.4, 'FPS', 1, ('274', 2, '', 'FPS')),
    (14.55, 'ms', 2, ('1455', 2, '', 'ms')),
    (0.25, 's', 2, ('025', 1, '', 's')),
    (1234, 'mm', 0, ('1234', None, '', 'mm')),
    (-3.2, '°', 1, ('32', 1, '-', '°')),
    (95, '%', 0, ('95', None, '', '%')),
    (-15.5, '°C', 1, ('155', 2, '-', '°C')),
    (123456789012345678901, '', 0, ('123456789012345678901', None, '', '')),
    (2.0, 'L/min', 3, ('2000', 1, '', 'L/min')),
    (-0.001, 'm', 2, ('000', 1, '', 'm')),
    (None, 'L/min', 2, ('---', None, '', 'L/min')),
    (float('nan'), 'V', 1, ('---', None, '', 'V')),
    (float('inf'), 'V', 1, ('---', None, '', 'V')),
])
def test_engineering_format(value, unit, precision, expected):
    assert format_quantity(value, unit, precision) == expected


@pytest.mark.parametrize(('value', 'expected'), [
    (0.125, ('125', 0, '', 'ms')),
    (-1250, ('125', 1, '-', 's')),
    (0.025, ('250', 2, '', 'µs')),
    (None, ('---', None, '', 'ms')),
])
def test_legacy_timing_formatter(value, expected):
    assert format_three_digits(value) == expected


def test_missing_stale_and_state_transitions(app):
    kpi = KpiCard('Temperature', unit='°C', decimals=1)
    assert kpi.readout.digits == '---'
    kpi.set_value(24.5, state='good')
    kpi.set_quality('stale')
    assert kpi.readout.digits == '245'
    assert kpi.badge.property('state') == 'stale'
    assert 'Stale' in kpi.badge.text()
    kpi.set_value(None, state='neutral')
    assert kpi.readout.digits == '---'
    assert kpi.readout.unit == '°C'
    pill = StatusPill('Stream')
    for state in theme.STATE_WORDS:
        pill.display(state, theme.STATE_WORDS[state], state)
        assert pill.state == state
        assert pill.toolTip() == state
        assert theme.STATE_WORDS[state] in pill.text()


def test_theme_persistence_and_live_refresh(app, settings):
    assert theme.load_theme_setting(settings) == 'control-room'
    selector = ThemeSelector(settings)
    card = KpiCard('Count', unit='')
    card.set_value(10, state='good')
    try:
        selector.setCurrentIndex(selector.findData('light-modern'))
        settings.sync()
        reopened = QtCore.QSettings(settings.fileName(), QtCore.QSettings.Format.IniFormat)
        assert theme.load_theme_setting(reopened) == 'light-modern'
        assert theme.CURRENT_THEME == 'light-modern'
        assert card.readout.color.name().lower() == theme.STATE_COLORS['good'].lower()
    finally:
        theme.select_theme(theme.DEFAULT_THEME)
        theme.apply_theme(app)


def test_widgets_initialize_and_render(app):
    tile = CameraTile('Feed', 'A')
    field = MetricField('Value')
    field.update_value('23', 'info')
    diag = DiagnosticsContainer()
    diag.add_widget(field)
    chart = HistoryChart('Signal', 'V', samples=3)
    chart.append(1)
    chart.append(None)
    chart.set_paused(True)
    chart.append(3)
    chart.set_paused(False)
    assert len(chart.line.getData()[1]) == 3
    assert chart.mean_line.value() == 2
    selector = SegmentedControl([('one', 'One', ''), ('two', 'Two', '')])
    choices = []
    selector.selected.connect(choices.append)
    selector.buttons['two'].click()
    assert choices == ['two']
    instrument = SevenSegmentDisplay('Flow')
    instrument.set_value(-123.457, 'm³/h', 3)
    for widget in (ApplicationHeader('Test'), instrument, StatusPill('Camera'), tile, diag,
                   chart, selector, ToggleSwitch('Pause')):
        widget.resize(440, 170)
        widget.show()
        app.processEvents()
        assert not widget.grab().isNull()
        widget.close()
    image = QtGui.QImage(30, 20, QtGui.QImage.Format.Format_RGB32)
    image.fill(QtGui.QColor('red'))
    tile.display(image)
    assert not tile.picture.pixmap().isNull()
    tile.reset()
    assert tile.picture.pixmap().isNull()
    assert not icon('logo', theme.COLORS['accent']).isNull()


def test_offline_gallery(app, settings):
    theme.select_theme(theme.load_theme_setting(settings))
    theme.apply_theme(app)
    gallery = Gallery(settings)
    try:
        gallery.show()
        app.processEvents()
        assert not gallery.grab().isNull()
        gallery.resize(620, 760)
        app.processEvents()
        assert gallery._columns == 2
        assert gallery.state_grid.itemAtPosition(2, 1).widget() is gallery.pills[-1]
        assert QtGui.QFontMetrics(theme.ui_font()).inFont('A')
        gallery.tiles[0].view_toggle.click()
        assert gallery.tiles[1].isHidden()
        gallery.tiles[0].view_toggle.click()
        assert not gallery.tiles[1].isHidden()
        gallery.toggle_fullscreen()
        assert gallery.isFullScreen()
        gallery.toggle_fullscreen()
        assert not gallery.isFullScreen()
        assert gallery.frame > 0
    finally:
        gallery.close()



@pytest.mark.parametrize(('width', 'height'), [(1920, 1080), (1536, 864), (1280, 720)])
def test_gallery_fits_full_hd_logical_sizes(app, settings, width, height):
    theme.select_theme(theme.DEFAULT_THEME)
    theme.apply_theme(app)
    gallery = Gallery(settings)
    try:
        gallery.resize(width, height)
        gallery.show()
        app.processEvents()
        for scroll in gallery.findChildren(QtWidgets.QScrollArea):
            assert scroll.verticalScrollBar().maximum() == 0
            assert scroll.horizontalScrollBar().maximum() == 0
    finally:
        gallery.close()
