# Design system

Control Room is the default. `theme.THEMES` supplies all ten names and palette values. Use `theme.COLORS` for surfaces, text, accents and borders. `theme.STATE_COLORS`, `STATE_MARKS` and `STATE_WORDS` provide semantic state indicators. Keep a text label or shape alongside state color. `theme.class_color(label)` deterministically picks a categorical detection color. Video overlay colors are constant across themes.

Use `ui_font()` for labels and controls, `display_font()` for overlines and `numeric_font()` for tabular readings. Font availability can vary by OS. `FONTS`, `SPACING`, `RADIUS` and `CARD_RADIUS` cover common sizes and treatments. The application-wide QSS maps established object names and semantic properties to the active tokens.

Before constructing the window, read the host's QSettings with `load_theme_setting(settings)`, call `select_theme(key)`, then `apply_theme(app)`. Use `ThemeSelector(settings)` for live theme changes and persistence. The stored key is `ui/theme`. Theme selection is application-wide.

CI checks the upstream contrast pairs and thresholds. Visual acceptance also covers font fallback, scale, clipping, and the appearance of text over video and state tints.
