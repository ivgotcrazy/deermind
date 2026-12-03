# Install the cluster entry and start this user's WSL distribution at Windows logon.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$distro = 'DeerMind-M1'
$wsl = Join-Path $env:SystemRoot 'System32\wsl.exe'

& $wsl --distribution $distro --user root --cd $PSScriptRoot --exec bash ./install.sh
if ($LASTEXITCODE -ne 0) {
    throw 'The DeerMind WSL ingress installation failed.'
}

# WSL systemd services alone do not keep a distribution running after the last
# Windows client exits. Use the current user's Startup folder; flock gives repeat
# installs and repeated logons a single keepalive, without a privileged Windows task.
$launcher = (Get-Command wslg.exe -CommandType Application -ErrorAction Stop).Source
$arguments = "-d $distro -- /usr/bin/flock -n -F /tmp/deermind-local-ingress.lock /usr/bin/sleep infinity"
$shortcutPath = Join-Path ([Environment]::GetFolderPath('Startup')) 'DeerMind-M1 local cluster.lnk'
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcutPath)
$description = 'Keep the DeerMind-M1 WSL cluster available to its local browser entry.'
if ((Test-Path -LiteralPath $shortcutPath) -and $shortcut.Description -ne $description) {
    throw "An unrelated shortcut already exists at $shortcutPath."
}
$shortcut.Description = $description
$shortcut.TargetPath = $launcher
$shortcut.Arguments = $arguments
$shortcut.WorkingDirectory = $env:USERPROFILE
$shortcut.WindowStyle = 7
$shortcut.Save()
Start-Process -FilePath $shortcutPath -WindowStyle Hidden
# Check the actual Linux lock, not just the return code of the shortcut launcher.
for ($attempt = 0; $attempt -lt 12; $attempt++) {
    Start-Sleep -Milliseconds 500
    & $wsl --distribution $distro --exec flock -n -E 79 /tmp/deermind-local-ingress.lock true
    if ($LASTEXITCODE -eq 79) { break }
}
if ($LASTEXITCODE -ne 79) {
    throw 'The Windows logon shortcut did not keep the WSL distribution running.'
}

$entry = 'http://127.0.0.1:5184/admin/'
& curl.exe --noproxy '*' --fail --silent --show-error --max-time 5 --output NUL $entry
if ($LASTEXITCODE -ne 0) {
    throw "Windows cannot reach $entry"
}
Write-Output "Ready: $entry and http://127.0.0.1:5184/student/"
