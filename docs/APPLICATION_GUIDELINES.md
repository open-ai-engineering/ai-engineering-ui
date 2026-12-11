# Application guidelines

Keep capture, inference, controller communication, and operation logic in the host application. Send widget updates through Qt signals on the GUI thread. Present numeric values with units, and represent missing readings and stale readings explicitly. Feed camera tiles QImages prepared by the host. Use StatusPill for operational state summaries and DiagnosticsContainer for detailed evidence.

## Visual acceptance

- [ ] Inspect Control Room against the upstream Stereo Vision Studio and exercise all nine alternate themes.
- [ ] Verify saved choices after restart in both applications.
- [ ] Check digits, signs, decimals, custom units, glow, inactive segments, and missing and stale states at typical display scales.
- [ ] Resize the gallery, expand each camera view, and enter and exit fullscreen.
- [ ] Check the integrated camera-first layout, typography, status pills, arming confirmation, and controls.

## Physical hardware acceptance

- [ ] With the robot disarmed, verify DirectShow camera, 50 Hz anti-flicker setup where supported, CPU inference and the default YOLO11s model.
- [ ] Confirm robot connection and supervised acceptance under the operator's existing procedure. Obtain explicit authorization before initiating physical motion.
- [ ] Verify the existing arming confirmation, communication error indication, and finish-current-transfer behavior in the authorized acceptance session.
- [ ] Keep visitors outside the guarded motion area. YOLO person detection is an operational trigger. The protective measures remain the responsibility of the site operator.

Software checks and physical acceptance are recorded separately. Release tagging and PyPI publishing await visual acceptance.
