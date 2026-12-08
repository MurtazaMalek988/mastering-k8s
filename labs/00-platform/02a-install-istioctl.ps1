# Installs the Istio CLI (istioctl) on Windows, no package manager needed.
# Downloads the latest Istio release zip (also contains samples/addons we use
# later for observability), extracts it, and puts istioctl on the User PATH.

$ErrorActionPreference = "Stop"

Write-Host "Finding latest Istio release..." -ForegroundColor Cyan
$rel = Invoke-RestMethod "https://api.github.com/repos/istio/istio/releases/latest"
$ver = $rel.tag_name
Write-Host "Latest Istio: $ver"

# pick the Windows amd64 zip asset (naming has varied across versions)
$asset = $rel.assets | Where-Object { $_.name -match 'win.*\.zip$' } | Select-Object -First 1
if (-not $asset) { throw "No Windows .zip asset found for $ver" }

$tmp  = Join-Path $env:TEMP $asset.name
Write-Host "Downloading $($asset.name) ..."
Invoke-WebRequest $asset.browser_download_url -OutFile $tmp

$dest = Join-Path $env:USERPROFILE ".istio\$ver"
if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
Write-Host "Extracting to $dest ..."
Expand-Archive $tmp -DestinationPath $dest

$exe = (Get-ChildItem $dest -Recurse -Filter istioctl.exe | Select-Object -First 1).FullName
if (-not $exe) { throw "istioctl.exe not found inside the archive" }
$bin = Split-Path $exe
Write-Host "istioctl at: $exe" -ForegroundColor Green

# add to User PATH permanently (for new shells)
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$bin*") {
    [Environment]::SetEnvironmentVariable("Path", "$userPath;$bin", "User")
    Write-Host "Added to User PATH (new shells will see it)."
}
# and make it work in THIS shell right now
$env:Path += ";$bin"

Write-Host "`nClient version:" -ForegroundColor Cyan
& $exe version --remote=false

Write-Host "`nNOTE: the full Istio release is at $dest (its samples/addons/ folder = observability later)." -ForegroundColor DarkGray
