# moonvoice setup: installs Python, the packages and the models into one folder (the plugin data folder or a
# folder the user chose). Called by the /moonvoice skill; nothing is installed outside that folder.
#   setup.ps1 -Data <plugin data> -Status           what is installed, default folder, free space, GPU
#   setup.ps1 -Data <plugin data> [-Target <dir>]   install (default: the plugin data folder; with -Target into
#                                                   <dir>\moonvoice, so uninstalling never touches other files)
#   setup.ps1 -Data <plugin data> -Uninstall        delete a chosen folder outside the plugin data folder
# NVIDIA GPU: clone voice (Qwen3-TTS) + Whisper on the GPU, ~16 GB on disk. Otherwise processor mode: Whisper on the
# CPU and the performance voices (Supertonic 3), ~1.5 GB.
param(
    [Parameter(Mandatory = $true)][string]$Data,
    [string]$Target = '',
    [switch]$Status,
    [switch]$Uninstall
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'  # Invoke-WebRequest is many times faster without its progress bar
$UvVersion = '0.13.9'
$UvSha256 = 'edd61f7f5728a56cc62455386661860bdfc7bab65872f39b0c25bdcc1d8e1beb'  # from the release's .sha256 file
$TurnUrl = 'https://huggingface.co/pipecat-ai/smart-turn-v3/resolve/f766f81d3cfdf7737ac64aad813d91bbfd56bf93/smart-turn-v3.2-cpu.onnx'
$TurnSha256 = '2bb026316b14a660486a75b1733cd3fbab8c2fd0314dc9af7be49f8cca967e4f'
$TurnMirror = 'https://github.com/eclipzemedia/moonvoice/releases/download/models-1/smart-turn-v3--smart-turn-v3.2-cpu.onnx'
$MinVramMb = 7500  # the clone voice (~6 GB) and Whisper (~1.5 GB) on the GPU; less: processor mode
$Root = Split-Path $PSScriptRoot -Parent
# models: the pinned revisions (scripts/models-mirror.json, same as MODEL_REVISIONS in the core) from Hugging Face,
# else from moonvoice's GitHub release (scripts/model_mirror.py)
$Fetch = Join-Path $Root 'scripts\model_mirror.py'
$Data = [IO.Path]::GetFullPath($Data)
$Pointer = Join-Path $Data 'home.txt'

function Get-Home {
    if (Test-Path $Pointer) { return ([IO.File]::ReadAllText($Pointer)).Trim() }
    return $Data
}

function Test-Gpu {
    if ($env:MOONVOICE_CPU -eq '1') { return $false }  # processor mode on request (testing)
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if (-not $smi) { return $false }
    try {
        $mb = (& $smi.Source --query-gpu=memory.total --format=csv,noheader,nounits 2>$null) | ForEach-Object { [int]$_ }
        return [bool]($mb | Where-Object { $_ -ge $MinVramMb })
    } catch { return $false }
}

function Step([string]$text) { Write-Output "$(Get-Date -Format HH:mm:ss) $text" }

function Test-VcRuntime {
    # Microsoft Visual C++ runtime 14.40 or newer: Whisper (ctranslate2) and onnxruntime need msvcp140(_1).dll,
    # which a fresh Windows lacks; older versions crash these packages (std::mutex change in 14.40)
    $dll = Join-Path $env:WINDIR 'System32\msvcp140_1.dll'
    if (-not (Test-Path $dll)) { return $false }
    $v = (Get-Item $dll).VersionInfo
    return ($v.FileMajorPart -gt 14) -or ($v.FileMajorPart -eq 14 -and $v.FileMinorPart -ge 40)
}

if ($Status) {
    $home_ = Get-Home
    $marker = Join-Path $home_ 'installed.json'
    if (Test-Path $marker) {
        Write-Output "INSTALLED in $home_ : $([IO.File]::ReadAllText($marker).Trim())"
    } else {
        $gpu = Test-Gpu
        $drive = (Get-Item ([IO.Path]::GetPathRoot($Data))).PSDrive
        $free = [math]::Round((Get-PSDrive $drive.Name).Free / 1GB)
        $size = if ($gpu) { '~16 GB on disk (NVIDIA GPU found: clone voice on the GPU)' } else { '~1.5 GB on disk (no NVIDIA GPU with 8 GB: processor mode)' }
        Write-Output "NOT INSTALLED. Default folder: $Data (drive $($drive.Name): $free GB free). Needs: $size."
    }
    exit 0
}

if ($Uninstall) {
    $home_ = Get-Home
    if ($home_ -ne $Data -and (Test-Path (Join-Path $home_ 'installed.json'))) {
        Remove-Item -Recurse -Force $home_
        Remove-Item -Force $Pointer
        Write-Output "Deleted $home_"
    } else {
        Write-Output "No folder outside the plugin data folder; /plugin uninstall deletes everything."
    }
    exit 0
}

try {
    $home_ = if ($Target) { Join-Path ([IO.Path]::GetFullPath($Target)) 'moonvoice' } else { $Data }
    New-Item -ItemType Directory -Force $home_ | Out-Null
    New-Item -ItemType Directory -Force $Data | Out-Null
    if ($home_ -ne $Data) {
        [IO.File]::WriteAllText($Pointer, $home_, (New-Object Text.UTF8Encoding $false))  # no BOM: read by run.cmd
    } elseif (Test-Path $Pointer) {
        Remove-Item -Force $Pointer
    }
    $gpu = Test-Gpu
    Step "Installing into $home_ ($(if ($gpu) { 'NVIDIA GPU' } else { 'processor mode' }))"

    # everything of uv stays inside the folder: its Python, its download cache (emptied at the end)
    $env:UV_CACHE_DIR = Join-Path $home_ 'uv-cache'
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $home_ 'python'
    $env:HF_HOME = Join-Path $home_ 'hf'
    $env:SUPERTONIC_CACHE_DIR = Join-Path $home_ 'supertonic3'
    $env:HF_HUB_DISABLE_PROGRESS_BARS = '1'

    if (-not (Test-VcRuntime)) {
        Step '[0/5] Microsoft Visual C++ runtime (Windows asks once for permission)'
        $vc = Join-Path $home_ 'vc_redist.x64.exe'
        Invoke-WebRequest 'https://aka.ms/vs/17/release/vc_redist.x64.exe' -OutFile $vc
        $sig = Get-AuthenticodeSignature $vc
        if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation') {
            Remove-Item $vc; throw 'Visual C++ runtime download is not signed by Microsoft'
        }
        try { $p = Start-Process $vc -ArgumentList '/install', '/quiet', '/norestart' -Verb RunAs -Wait -PassThru }
        finally { Remove-Item $vc -ErrorAction SilentlyContinue }
        if (-not (Test-VcRuntime)) {
            throw "Visual C++ runtime not installed (exit $($p.ExitCode)); install https://aka.ms/vs/17/release/vc_redist.x64.exe and run the setup again"
        }
    }
    Step '[1/5] Installer (uv)'
    $uvDir = Join-Path $home_ 'uv'
    $uv = Join-Path $uvDir 'uv.exe'
    if (-not (Test-Path $uv)) {
        if (Test-Path $uvDir) { Remove-Item $uvDir -Recurse -Force }  # leftovers of an interrupted run
        New-Item -ItemType Directory -Force $uvDir | Out-Null
        $zip = Join-Path $home_ 'uv.zip'
        Invoke-WebRequest "https://github.com/astral-sh/uv/releases/download/$UvVersion/uv-x86_64-pc-windows-msvc.zip" -OutFile $zip
        if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $UvSha256) { Remove-Item $zip; throw 'uv download damaged (checksum)' }
        # .NET instead of Expand-Archive: its module failed to load on a fresh Windows (Sandbox test 05.12.)
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        [IO.Compression.ZipFile]::ExtractToDirectory($zip, $uvDir)
        Remove-Item $zip
    }

    Step '[2/5] Python 3.13 and packages'
    $venv = Join-Path $home_ 'venv'
    $py = Join-Path $venv 'Scripts\python.exe'
    if (-not (Test-Path $py)) { & $uv venv --python 3.13 --managed-python $venv; if ($LASTEXITCODE) { throw 'uv venv failed' } }
    if ($gpu) {
        & $uv pip install --python $py torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
        if ($LASTEXITCODE) { throw 'torch install failed' }
        & $uv pip install --python $py -r (Join-Path $Root 'requirements-gpu.txt')
    } else {
        & $uv pip install --python $py -r (Join-Path $Root 'requirements.txt')
    }
    if ($LASTEXITCODE) { throw 'package install failed' }

    $stt = if ($gpu) { 'mobiuslabsgmbh/faster-whisper-large-v3-turbo' } else { 'Systran/faster-whisper-small' }
    Step "[3/5] Speech recognition ($stt)"
    & $py $Fetch fetch $stt
    if ($LASTEXITCODE) { throw 'Whisper download failed' }

    Step '[4/5] Voices'
    if ($gpu) {
        & $py $Fetch fetch 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'
        if ($LASTEXITCODE) { throw 'clone voice download failed' }
    }
    & $py $Fetch fetch 'Supertone/supertonic-3' $env:SUPERTONIC_CACHE_DIR
    if ($LASTEXITCODE) { throw 'performance voices download failed' }
    & $py -c "from supertonic import TTS; TTS(model='supertonic-3')"
    if ($LASTEXITCODE) { throw 'performance voices download failed' }

    Step '[5/5] End of sentence detection (Smart Turn v3)'
    $turn = Join-Path $home_ 'models\smart-turn'
    New-Item -ItemType Directory -Force $turn | Out-Null
    $onnx = Join-Path $turn 'smart-turn-v3.2-cpu.onnx'
    foreach ($url in $TurnUrl, $TurnMirror) {  # Hugging Face, else moonvoice's GitHub release
        if ((Test-Path $onnx) -and (Get-FileHash $onnx -Algorithm SHA256).Hash -eq $TurnSha256) { break }
        try { Invoke-WebRequest $url -OutFile $onnx } catch { Write-Output "Smart Turn download failed: $url" }
    }
    if (-not (Test-Path $onnx) -or (Get-FileHash $onnx -Algorithm SHA256).Hash -ne $TurnSha256) {
        Remove-Item $onnx -ErrorAction SilentlyContinue; throw 'Smart Turn download damaged (checksum)'
    }

    & $uv cache clean | Out-Null  # no second copy of the packages
    $info = @{ version = (Get-Content (Join-Path $Root '.claude-plugin\plugin.json') -Raw | ConvertFrom-Json).version
               gpu = $gpu; date = (Get-Date -Format 'yyyy-MM-dd') } | ConvertTo-Json -Compress
    [IO.File]::WriteAllText((Join-Path $home_ 'installed.json'), $info, (New-Object Text.UTF8Encoding $false))
    Step 'DONE. Reconnect the server: /mcp > plugin:moonvoice:voice > Reconnect, then /moonvoice.'
} catch {
    Step "ERROR: $($_.Exception.Message)"
    exit 1
}
