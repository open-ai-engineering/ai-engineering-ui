# Migration guide

1. Install `ai-engineering-ui` into the application's Python environment.
2. Configure the QApplication and use the host's existing QSettings namespace.
3. Replace timing instruments with `SevenSegmentDisplay` and retain `set_milliseconds()` where adaptive time units are expected. Use `set_value(value, unit, decimals)` for fixed units. Choose KpiCard when a title, state, and secondary line are useful.
4. Pass semantic state and descriptive text to StatusPill. Feed CameraTile processed QImages and wire expansion to your window's view selection.
5. Add host-specific diagnostics to DiagnosticsContainer. Keep stereo timestamps, CRC decoding, clock synchronization, image adjustments, and camera pipeline code in their owning application.
6. Verify GUI changes offscreen and compare protected operational code against the source before hardware acceptance.

The operator integration is available as `robot_vision_studio_shared_ui.py`. Its original script remains on the operator workstation. Keep the existing host dependencies and run the copy from that environment.
