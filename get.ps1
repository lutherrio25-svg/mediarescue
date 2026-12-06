# get.ps1 -- from a git checkout to the installed program in one step.
#
# git carries the source; the program itself lives on the releases page, because binaries in git
# history make every clone carry them forever. This fetches the newest release's installer,
# verifies its SHA-256 against the SHA256SUMS.txt that shipped beside it, and runs it.
#
#   powershell -ExecutionPolicy Bypass -File get.ps1                # download, verify, install
#   powershell -ExecutionPolicy Bypass -File get.ps1 -DownloadOnly  # stop after verifying
param([switch]$DownloadOnly)
$ErrorActionPreference = "Stop"
$repo = "lutherrio25-svg/mediarescue"

$latest = Invoke-RestMethod "https://api.github.com/repos/$repo/releases/latest"
$setup = $latest.assets | Where-Object { $_.name -like "*-setup.exe" } | Select-Object -First 1
$sidecar = $latest.assets | Where-Object { $_.name -eq ($setup.name + ".sha256") } | Select-Object -First 1
if (-not $setup -or -not $sidecar) { throw "release $($latest.tag_name) is missing the installer or its .sha256 sidecar" }

$work = Join-Path $env:TEMP "mediarescue-get"
New-Item -ItemType Directory -Force -Path $work | Out-Null
$exe = Join-Path $work $setup.name
Write-Output "downloading $($setup.name) ($([math]::Round($setup.size / 1MB, 1)) MB) from $($latest.tag_name)..."
Invoke-WebRequest $setup.browser_download_url -OutFile $exe
Invoke-WebRequest $sidecar.browser_download_url -OutFile (Join-Path $work $sidecar.name)

# verify against the sidecar digest: the installer is unsigned, so the digest is the receipt
$want = ((Get-Content (Join-Path $work $sidecar.name) -Raw) -split "\s+")[0].ToLower()
$got = (Get-FileHash -Algorithm SHA256 -Path $exe).Hash.ToLower()
if ($got -ne $want) { throw "digest mismatch: expected $want, got $got" }
Write-Output "sha256 verified: $got"

if ($DownloadOnly) { Write-Output "installer kept at $exe"; exit 0 }
Write-Output "installing (one admin prompt)..."
$p = Start-Process $exe -Verb RunAs -PassThru -Wait -ArgumentList "/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART"
if ($p.ExitCode -ne 0) { throw "installer exited with code $($p.ExitCode)" }
Write-Output "done: mediarescue is in C:\Program Files\mediarescue (Start Menu entry created)"
