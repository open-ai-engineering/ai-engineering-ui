# ADR 0001 · Presentation library boundary

**Status:** Accepted for development, pending visual acceptance.

Extract and pin the upstream Qt painters and tokens. Accept values, state descriptions and QImages at the library boundary. Keep source hardware and model dependencies in the owning host. Use PyQtGraph for history and native Qt image rendering for feeds supplied by the host. Use QSettings in each application's namespace for theme persistence.

This preserves the original rendering vocabulary and lets the gallery run from synthetic data. Stereo thresholds, timestamp decoding, synchronization, ROI, and inference operations stay in the upstream application. Visual parity depends on the operator's font availability, display scale, and camera setup.
