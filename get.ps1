# Glance one-line installer for Windows:
#   irm https://raw.githubusercontent.com/lunashirley/glance/main/get.ps1 | iex
# It downloads the latest release, runs its installer, then deletes the download.
# Options go to the installer:
#   & ([scriptblock]::Create((irm https://raw.githubusercontent.com/lunashirley/glance/main/get.ps1))) -Uninstall
# -DryRun and -Target work the same way. GLANCE_ZIP installs from another URL or a local zip.
param([switch]$Uninstall, [switch]$DryRun, [string]$Target)

# A child scope, so nothing here changes the settings of the window it runs in.
& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    $zip = if ($env:GLANCE_ZIP) { $env:GLANCE_ZIP } else { 'https://github.com/lunashirley/glance/releases/latest/download/Glance.zip' }
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ('glance-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
    New-Item -ItemType Directory $tmp | Out-Null
    try {
        Write-Host 'Downloading Glance...'
        if ($zip -match '^https?://') { Invoke-WebRequest $zip -OutFile "$tmp\Glance.zip" -UseBasicParsing }
        else { Copy-Item $zip "$tmp\Glance.zip" }
        Expand-Archive "$tmp\Glance.zip" $tmp
        $installer = (Get-ChildItem "$tmp\Glance-*\installer\windows.ps1").FullName
        $options = @()
        if ($Uninstall) { $options += '-Uninstall' }
        if ($DryRun) { $options += '-DryRun' }
        if ($Target) { $options += '-Target', $Target }
        # A separate PowerShell, as Install Glance.cmd uses: the installer ends with exit, which would close this window.
        powershell -NoProfile -ExecutionPolicy Bypass -File $installer @options
    } catch {
        Write-Host "Glance could not be downloaded: $($_.Exception.Message)" -ForegroundColor Yellow
    } finally {
        Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    }
}
