# UniFetch v4 verification — 28 November 2026

This release uses a local Chrome native helper. The earlier browser-only v3 did not complete a live YouTube download and is not the v4 engine.

## Passed locally

- Manifest, version and JavaScript validation; Python syntax checks.
- Fifteen JS unit tests, including MP4/WebM remuxing with both audio and video tracks.
- Real Chrome direct-file saving, failed-download handling, cancellation, settings/history and theme persistence.
- Native bridge request/event fixture: completion, failure without a saved file, cancellation, and job events after popup close. This fixture substitutes the native port; it is not a live YouTube test.
- Automatic current-video detection, bottom-right launcher, real Chrome side panel, navigation following, popup shortcut, synchronized themes and 320px layout.
- Shared engine auth/URL/format/file-validation regressions, including rejecting HLS payloads mislabeled MP4 and unsupported multichannel audio.

The final native path completed the same sample on 29 November through real Chrome native messaging with the popup closed: **14,544,507 bytes, 634.62458 seconds, both tracks, 13.573 seconds elapsed** from download start through local save. This is one observed run, not a speed guarantee.

The current engine previously completed the public Blender Big Buck Bunny sample aqz-KE-bpKQ on 25 November: 14,544,507-byte MP4, both tracks, 634.62458 seconds. That test covered the local engine and an HTTPS web adapter; the final native-helper result is reported above.

## Platform scope

Windows installer and native-host verification are run locally. GitHub Actions runs fresh helper setup, native protocol, unit tests and Chrome UI fixtures on Windows, macOS 15 Apple Silicon and macOS 15 Intel. Check the release commit's Actions status for results. Automated Mac runner tests do not cover Finder/Gatekeeper dialogs on a physical MacBook, and no claim is made for every older macOS release.

Source availability and transfer speed vary. The suite does not prove every YouTube video, sustained maximum bandwidth, protected content, or files beyond the 256 MiB memory limit.
