"""Shared Qt presentation components for Open AI Engineering applications."""

from .history import HistoryChart
from .icons import icon, pixmap
from .layout import ApplicationHeader, CameraTile, ThemeSelector
from .seven_segment import SevenSegmentDisplay, format_quantity, format_three_digits
from .widgets import CheckBox, DiagnosticsContainer, KpiCard, MetricField, SegmentedControl, StatusPill, ToggleSwitch

__version__ = '0.1.0'
__all__ = [
    'ApplicationHeader', 'CameraTile', 'CheckBox', 'DiagnosticsContainer', 'HistoryChart', 'KpiCard',
    'MetricField', 'SegmentedControl', 'SevenSegmentDisplay', 'StatusPill', 'ThemeSelector',
    'ToggleSwitch', 'format_quantity', 'format_three_digits', 'icon', 'pixmap',
]
