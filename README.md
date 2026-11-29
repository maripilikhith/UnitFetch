# UniFetch 4 — Windows & Mac

A Chrome extension that detects the current YouTube video and downloads directly to your computer using a local helper. No hosting account, server, tunnel, or always-open terminal is needed after setup.

[Download Windows + Mac ZIP](https://github.com/maripilikhith/UnitFetch/releases/download/v4.0.1/UniFetch-v4.0.1-Windows-Mac.zip) · [Releases](https://github.com/maripilikhith/UnitFetch/releases)

## Install once

1. Download the ZIP and extract it to a permanent folder.
2. Run **Setup Windows.cmd** on Windows, or **Setup Mac.command** on your Mac. Setup downloads private Python and download-engine dependencies, and uses Node.js 22+ if installed or downloads a private copy and registers the helper for your Chrome account. No administrator access is normally required. If an organizational Application Control policy blocks the downloaded runtime, install an approved Python 3.11+ and rerun setup; do not disable security controls.
3. Open `chrome://extensions`, enable **Developer mode**, choose **Load unpacked**, and select the **UniFetch** subfolder containing `manifest.json`.
4. Pin UniFetch. Open a YouTube video, click the extension, choose a quality, and download.

GitHub **Code → Download ZIP** also works: run setup in the extracted repository, then load its UniFetch subfolder. Chrome cannot register a native helper through Load unpacked alone, so step 2 is required once. Keep the extracted folder in place. If you move it, rerun setup and reload the extension.

On macOS, if the downloaded command is blocked, use Finder's Open action or the approval offered in System Settings → Privacy & Security for this specific file. Do not disable Gatekeeper. If the ZIP extractor lost executable permissions, open Terminal, type `bash `, drag **Setup Mac.command** onto it, and press Return. The installer selects Apple Silicon or Intel automatically.

After setup, Chrome starts the helper automatically. You can close the popup during a download; keep Chrome and the computer running. Files save in **Downloads / UniFetch**. The save-location preference applies to direct file links; YouTube files use that fixed local folder. **Show file** reveals them in Explorer or Finder.

## Features and speed

- Automatic YouTube link detection, pasted links, bottom-right page button, and Chrome side panel.
- White/light-blue and dark themes, quality choices, combined video/audio percentage, downloaded/total and remaining sizes, speed, estimated time left, cancellation, and recent history.
- Public, finished YouTube videos with video and stereo audio, in MP4 or WebM.
- Downloads travel directly from the source to your computer. There is no tunnel bandwidth limit or browser-to-server retransfer. Up to eight media fragments can download concurrently when the source uses fragments.
- Direct MP4, WebM, M4V and MOV links still use Chrome's download manager.

Actual speed depends on YouTube, your connection and the selected format; no fixed speed is guaranteed. This release keeps a **256 MiB combined media limit**, ten-minute source-download deadline, and two-minute merge deadline because its lossless merger buffers media in memory. Select lower quality for long videos.

No playlists, live/upcoming videos, private/paid/DRM-protected media, imported browser cookies, or verification bypass. YouTube can still reject individual videos or connections. Save only videos you are authorized to download.

## Compatibility and updates

Windows x64 and macOS Apple Silicon/Intel installers are included. macOS CI targets macOS 15 on both architectures; older Macs are not independently validated. Requires desktop Chrome 120+; browser testing uses current Chrome for Testing.

To update, finish active downloads, replace the files, rerun the setup for your OS, click **Reload** at `chrome://extensions`, and refresh YouTube. The extension ID stays the same. Setup needs internet access and downloads several runtime archives on first use.

Run **Uninstall helper.cmd** or **Uninstall Mac.command** to remove Chrome's helper registration. Downloaded videos are kept. You may then remove the extracted folder after closing Chrome.

## Development

```text
npm ci --ignore-scripts
npm run check
npm test
npm run test:browser
npm run test:engine
npm run test:ui
npm run package
```

Run the OS setup before `python scripts/native-protocol-test.py`. The release ZIP includes setup sources and bundled merger libraries, but excludes private configurations, generated runtimes, keys and state. Third-party notices and corresponding source are in `UniFetch/vendor`. See [architecture](DESIGN.md) and [test results](TEST-RESULTS.md).
