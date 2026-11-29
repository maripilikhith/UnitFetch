$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimeRoot = Join-Path $projectRoot '.tools\runtime'
New-Item -ItemType Directory -Force -Path $runtimeRoot | Out-Null
$uvArchive = Join-Path $runtimeRoot 'uv.zip'
$uvDirectory = Join-Path $runtimeRoot 'uv'
Write-Host 'Installing private helper dependencies. No administrator rights needed.'
if (!(Test-Path -LiteralPath $uvArchive)) {
    Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/astral-sh/uv/releases/download/0.13.10/uv-x86_64-pc-windows-msvc.zip' -OutFile $uvArchive
}
if ((Get-FileHash -LiteralPath $uvArchive -Algorithm SHA256).Hash.ToLower() -ne '297b3881fe1adfb922becc2c1613202abb41dc83ea5ff43d472aa087ca1f8683') { throw 'UV checksum mismatch.' }
Expand-Archive -LiteralPath $uvArchive -DestinationPath $uvDirectory -Force
$uvExecutable = Join-Path $uvDirectory 'uv.exe'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $runtimeRoot 'python'
$env:UV_CACHE_DIR = Join-Path $runtimeRoot 'cache'
$env:UV_NO_MODIFY_PATH = '1'
$venvDirectory = Join-Path $runtimeRoot 'venv'
if (!(Test-Path -LiteralPath (Join-Path $venvDirectory 'Scripts\python.exe'))) {
    $systemPython = $null
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCommand -and $pythonCommand.Source -notlike '*WindowsApps*') {
        $candidate = & $pythonCommand.Source -c 'import sys; sys.exit(1) if sys.version_info < (3,11) else print(sys.executable)'
        if ($LASTEXITCODE -eq 0 -and $candidate) { $systemPython = $candidate.Trim() }
    }
    if ($systemPython) { & $uvExecutable venv --python $systemPython $venvDirectory }
    else { & $uvExecutable venv --managed-python --python 3.13 $venvDirectory }
    if ($LASTEXITCODE -ne 0) { throw 'Python runtime installation failed. If Application Control blocks it, install an approved Python 3.11+ from python.org and rerun setup; do not disable security controls.' }
}
$pythonExecutable = Join-Path $venvDirectory 'Scripts\python.exe'
& $uvExecutable pip install --python $pythonExecutable -r (Join-Path $projectRoot 'server\requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Download engine installation failed.' }
& $pythonExecutable (Join-Path $PSScriptRoot 'configure.py')
if ($LASTEXITCODE -ne 0) { throw 'Helper registration failed.' }
Write-Host 'Setup complete. Load the UniFetch folder at chrome://extensions, or reload the installed extension.'
