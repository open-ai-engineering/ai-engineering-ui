# Widget catalog

Import these public names from `ai_engineering_ui`. Create widgets after the QApplication and theme setup.

| Component | Public operations |
| --- | --- |
| `SevenSegmentDisplay(title, color, parent, show_title)` | `set_value(value, unit, decimals)`, `set_milliseconds(value)`, `set_color(color)` |
| `KpiCard(title, subtitle, *, unit, decimals, badge_help)` | `set_value(value, secondary, state)`, `set_quality(state)`. Optional `badge_clicked` signal when a badge action is configured |
| `StatusPill(label, parent, min_width)` | `display(state, message, detail)`, `set_clickable()` and the inherited `clicked` signal |
| `MetricField(label)` | `update_value(text, state)` |
| `HistoryChart(quantity, unit, samples, *, compact=False)` | `append(value)`, `clear()`, `set_paused(paused)`. Compact mode uses a horizontal heading and shows the rolling mean beside it. Invalid samples form gaps. Pausing freezes the displayed chart while samples accumulate in a bounded buffer |
| `CameraTile(title, badge)` | `display(QImage)`, `reset()`, `set_expanded(bool)`, `expand_requested` signal. The host controls which views are visible |
| `ApplicationHeader(title, caption)` | `add_action(widget)`, `set_compact(bool)` |
| `SegmentedControl(options)` | Provide `(key, label, tooltip)` entries. Use `select(key, emit=True)`, `clear_selection()`, and the `selected(str)` signal |
| `DiagnosticsContainer()` | `add_widget(widget)`. The host supplies diagnostics content |
| `CheckBox(text)` | Standard QCheckBox API with a themed indicator and visible check mark |
| `ToggleSwitch(text)` | Standard QCheckBox API |
| `ThemeSelector(settings)` | QComboBox with persistent theme selection |
| `icon(name, color, size)`, `pixmap(name, color, size)` | Paint vector glyphs at Qt pixel densities |

`format_quantity(value, unit, decimals)` returns digits, decimal position, sign and unit. The fixed precision range is 0–12, and custom unit text is drawn separately. Missing or nonfinite values show dashes. Keep a previous reading visible during staleness with `set_quality('stale')`. `format_three_digits(milliseconds)` retains the upstream timing scaling and tuple format. Omit a KPI card's unit for legacy timing behavior, or use an empty string for a unitless engineering value.
