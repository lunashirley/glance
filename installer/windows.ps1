# Glance installer for Windows. Run through "Install Glance.cmd" / "Uninstall Glance.cmd".
# -DryRun writes the files to -Target (default: a temp folder) and only prints registry and Claude Code changes.
param([switch]$Uninstall, [switch]$DryRun, [string]$Target)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$pythonUrl = 'https://www.python.org/downloads/windows/'
$claudeUrl = 'https://code.claude.com/docs/en/setup'

function Stop-Install([string[]]$Lines) {
    Write-Host ''
    foreach ($l in $Lines) { Write-Host $l -ForegroundColor Yellow }
    exit 1
}

# The WindowsApps python.exe is a Store shortcut that opens the Store instead of running Python, so it is never tried.
function Test-Python([string]$Exe, [string[]]$Pre = @()) {
    if (-not $Exe -or $Exe -match '\\WindowsApps\\' -or -not (Test-Path $Exe)) { return $null }
    try {
        $out = & $Exe @Pre -c 'import sys; print(sys.version_info >= (3, 9)); print(sys.executable)' 2>$null
        if ($LASTEXITCODE -eq 0 -and $out[0] -eq 'True' -and $out[1] -notmatch '\\WindowsApps\\') { return $out[1] }
    } catch { }
    return $null
}

function Find-Python {
    $onPath = foreach ($n in 'python', 'python3') { (Get-Command $n -All -CommandType Application -ErrorAction SilentlyContinue).Source }
    foreach ($c in $onPath) { $p = Test-Python $c; if ($p) { return $p } }
    $py = (Get-Command py -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
    if ($py) { $p = Test-Python $py @('-3'); if ($p) { return $p } }
    # python.org installs without the PATH box ticked
    $folders = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue |
        Sort-Object { [int]($_.Directory.Name -replace '\D', '') } -Descending
    foreach ($f in $folders) { $p = Test-Python $f.FullName; if ($p) { return $p } }
    return $null
}

function Find-Claude {
    $candidates = @((Get-Command claude -All -CommandType Application -ErrorAction SilentlyContinue).Source) +
        "$env:USERPROFILE\.local\bin\claude.exe", "$env:APPDATA\npm\claude.cmd"
    foreach ($c in $candidates) {
        if (-not $c -or -not (Test-Path $c)) { continue }
        try {
            $v = & $c --version 2>$null
            if ($LASTEXITCODE -eq 0) { return @{ Path = $c; Version = "$v".Trim() } }
        } catch { }
    }
    return $null
}

try {
    if ($DryRun -and -not $Target) { $Target = Join-Path $env:TEMP 'glance-dry-run' }
    $python = Find-Python
    $claude = Find-Claude
    $extra = @()
    if ($Target) { $extra += '--target', $Target }
    if ($DryRun) { $extra += '--dry-run' }

    if ($Uninstall) {
        if (-not $python) {
            # Python is gone, so do the essentials here.
            $dir = if ($Target) { $Target } else { Join-Path $env:LOCALAPPDATA 'Glance' }
            foreach ($k in 'HKCU:\Software\Google\Chrome\NativeMessagingHosts\com.luna.glance', 'HKCU:\Software\Microsoft\Edge\NativeMessagingHosts\com.luna.glance') {
                if ($DryRun) { Write-Host "[dry-run] remove $k" } else { Remove-Item $k -ErrorAction SilentlyContinue }
            }
            if ($DryRun) { Write-Host "[dry-run] delete folder $dir" } else { Remove-Item $dir -Recurse -Force -ErrorAction SilentlyContinue }
            Write-Host 'Glance helper removed. If you used Send to session, also run: claude mcp remove --scope user glance'
        } else {
            $claudeArg = if ($claude) { @('--claude', $claude.Path) } else { @() }
            & $python (Join-Path $root 'installer\setup.py') uninstall @claudeArg @extra
            if ($LASTEXITCODE -ne 0) { exit 1 }
        }
        Write-Host ''
        Write-Host 'Last step: remove Glance in chrome://extensions (or edge://extensions).'
        exit 0
    }

    Write-Host 'Installing Glance...'
    if (-not $python) {
        Stop-Install @(
            'Glance needs Python 3.9 or later, and none was found.',
            "1. Download Python from $pythonUrl",
            '2. In the installer, tick "Add python.exe to PATH" before clicking Install Now.',
            '3. Run Install Glance again.')
    }
    if (-not $claude) {
        Stop-Install @(
            'Glance needs Claude Code, and it was not found.',
            "1. Install it: $claudeUrl",
            '2. Open a new terminal, run "claude" once and sign in with your Claude account.',
            '3. Run Install Glance again.')
    }
    Write-Host "Found Claude Code $($claude.Version)"

    & $python (Join-Path $root 'installer\setup.py') install --python $python --claude $claude.Path @extra
    if ($LASTEXITCODE -ne 0) { exit 1 }

    $ext = Join-Path $(if ($Target) { $Target } else { Join-Path $env:LOCALAPPDATA 'Glance' }) 'extension'
    if (-not $DryRun) { Set-Clipboard -Value $ext }
    Write-Host ''
    Write-Host 'Done. Last step, in Chrome (or Edge):' -ForegroundColor Green
    Write-Host '  1. Open chrome://extensions and switch on Developer mode (top right).'
    Write-Host '  2. Click "Load unpacked" and choose this folder (its path is on your clipboard, paste it in the address bar):'
    Write-Host "     $ext"
    Write-Host '  3. The Glance setup page opens and checks everything.'
    Write-Host 'Already had Glance? Click its reload icon in chrome://extensions instead.'
} catch {
    Stop-Install @("Glance could not be installed: $($_.Exception.Message)",
        'Send a screenshot of this window to whoever shared Glance with you.')
}
