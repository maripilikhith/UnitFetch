# UniFetch 4 architecture

The popup and side panel share settings, previews and history. The isolated YouTube content script can request the panel but cannot start downloads. The background worker validates exact extension UI senders and uses Chrome native messaging to communicate with com.unifetch.downloader. A persistent native port keeps the worker available during jobs.

The helper is started on demand by Chrome, with an exact allowed extension origin. Native messages contain bounded metadata and job events, never media bytes. Inspect tokens and format choices are validated inside the helper. Downloads and merges run in child processes; cancellation and Chrome disconnect terminate active work. Failed or interrupted work is never marked complete. Completed helper history supports reconnects and file reveal.

The shared Python engine uses pinned yt-dlp/EJS with a private Node runtime. Only direct HTTPS/DASH media formats are selected; HLS MPEG-TS payloads are excluded from MP4 remuxing. Supported stereo audio is paired with video. Eight fragment connections are allowed when applicable. Combined bytes are capped at 256 MiB and download/merge subprocesses have deadlines. Mediabunny remuxes without FFmpeg, checks both tracks and approximate duration, then the helper moves the verified file to Downloads / UniFetch.

Windows setup installs a pinned, checksum-verified uv bootstrap, managed Python and a private Node distribution, then registers an HKCU Chrome native host. Mac setup selects Apple Silicon or Intel runtimes and writes the current user's Chrome native-host manifest and executable shell launcher. Absolute executable paths avoid reliance on GUI Chrome's PATH. No administrator privileges, network listener or hosted account is needed by the extension.

The server directory also retains the optional HTTP adapter from development, but the extension does not start or call it. The native host imports the shared engine without opening a port. Legacy v2 helper source and unused browser extraction modules remain for regression/source continuity; the active entry point is helper/native_host.py.

Public ZIP packaging includes both OS installers and source dependencies while excluding generated host launchers, private configs, runtime binaries, credentials and state. Mac command files have executable ZIP attributes. GitHub CI tests Windows plus macOS Apple Silicon and Intel; live source availability is checked separately from deterministic fixtures.
