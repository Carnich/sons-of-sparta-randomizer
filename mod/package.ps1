# Makes the zip for playtesters: the port with our changes, the randomizer, a small Python and the page TESTERS.md. Uploads nothing.
#   .\mod\package.ps1 0.1.1              everything (a Release build of the port: slow the first time)
#   .\mod\package.ps1 0.1.2 -KeepPort    only the randomizer changed: takes the port as it was packaged last time
# The zip ends up in port\dist\testers. Try it somewhere else, never inside that folder.
param([Parameter(Mandatory)][ValidatePattern('^[\w.-]+$')][string]$Name, [switch]$KeepPort, [string]$Port, [string]$Msys = $(if ($env:MSYS2_ROOT) { $env:MSYS2_ROOT } else { 'C:\msys64' }))
$ErrorActionPreference = 'Stop'
if (-not $Port) { $Port = Join-Path (Split-Path $PSScriptRoot) 'port' }
if ($target = (Get-Item $Port).Target) { $Port = @($target)[0] }  # port may be a link; its build does not work in a path with spaces
$work = Split-Path $PSScriptRoot
$python = 'python-3.13.17-embed-amd64'  # the same version as research\.venv, whose libraries go in
$pythonHash = '9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38'  # from python.org's own .spdx.json

$top = Join-Path $Port "dist\testers\SonsOfSparta-Randomizer-$Name"
foreach ($used in 'user', 'game') { if (Test-Path (Join-Path $top $used)) { throw "$top was played in (it has a folder '$used'). Take another name." } }

if (-not $KeepPort) {
    $env:SOS_TEST_BUILD = '1'
    try { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Port 'tools\package.ps1') } finally { $env:SOS_TEST_BUILD = $null }
    if ($LASTEXITCODE) { throw 'The port could not be packaged; the reason is above' }
}
$stage = Get-ChildItem (Join-Path $Port 'dist') -Directory -Filter 'SonsOfSpartaPC-v*-windows-x64' | Sort-Object LastWriteTime | Select-Object -Last 1
if (-not $stage) { throw 'There is no packaged port yet: run this without -KeepPort' }

if (Test-Path $top) { Remove-Item $top -Recurse -Force }  # an earlier try with the same name
New-Item -ItemType Directory -Force (Split-Path $top) | Out-Null
Copy-Item $stage.FullName $top -Recurse

# The mod
& (Join-Path $PSScriptRoot 'build.ps1') -Port $Port -Msys $Msys -To $top
$mod = Join-Path $top 'mods\randomizer'
& (Join-Path $Msys 'clang64\bin\llvm-strip.exe') (Join-Path $mod 'randomizer.dll')
if ($LASTEXITCODE) { throw 'llvm-strip failed' }
$json = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'mod.json'))
$only = $json.Replace('"CUSA57767-1.00", ', '')  # seeds are made for 1.01
if ($only -eq $json) { throw 'mod.json changed: look at "builds" in this script' }
if ($Name -match '^\d+\.' -and -not $json.Contains("`"version`": `"$Name`"")) { throw "mod.json has another version than $Name" }
[IO.File]::WriteAllText((Join-Path $mod 'mod.json'), $only)
[IO.File]::WriteAllText((Join-Path $mod 'generator.txt'), "python\python.exe`nrandomizer\start.py`n")
[IO.File]::WriteAllText((Join-Path $mod 'version.txt'), "$Name, $(Get-Date -Format 'yyyy-MM-dd HH:mm')`n")

# Python and the libraries that cut the icons. Without FMOD (sound, and its licence does not allow passing it on).
$zip = Join-Path $PSScriptRoot "build\$python.zip"
if (-not (Test-Path $zip)) {
    [Net.ServicePointManager]::SecurityProtocol = 'Tls12'
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest "https://www.python.org/ftp/python/3.13.17/$python.zip" -OutFile $zip -UseBasicParsing
}
if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $pythonHash) { throw "$zip is not the file of python.org. Delete it and try again." }
$folder = Join-Path $mod 'python'
Expand-Archive $zip $folder
[IO.File]::WriteAllText((Join-Path $folder 'python313._pth'), "python313.zip`n.`nLib\site-packages`n..\randomizer`n..\research\tools`n")
$packages = Join-Path $folder 'Lib\site-packages'
& robocopy (Join-Path $work 'research\.venv\Lib\site-packages') $packages /E /XD tests __pycache__ pip 'pip-*' 'fmod_toolkit*' 'pyfmodex*' /XF *.pdb /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw 'The Python libraries could not be copied' }
[IO.File]::WriteAllText((Join-Path $packages 'fmod_toolkit.py'), "# Left out on purpose: only for sound, which the randomizer never reads.`n")

# Our scripts, and the source that the licence of the port (GPL) asks for
foreach ($part in 'randomizer', 'research\tools', 'research\dump\map', 'source\mod') { New-Item -ItemType Directory -Force (Join-Path $mod $part) | Out-Null }
foreach ($file in 'start.py', 'randomize.py', 'fill.py', 'places.py', 'world.py', 'logic.json', 'tracker.py', 'tracker.html', 'report.py', 'make_icons.py', 'window.py') { Copy-Item (Join-Path $work "randomizer\$file") (Join-Path $mod 'randomizer') }
foreach ($file in 'level_objects.py', 'render_levels.py', 'map_grading.py', 'map_effects.py', 'icons.py', 'icon_places.json') { Copy-Item (Join-Path $work "research\tools\$file") (Join-Path $mod 'research\tools') }
$pictures = Get-ChildItem (Join-Path $work 'research\dump\map') -Filter *.webp  # the map as we drew it
if ($pictures.Count -lt 1000) { throw "Only $($pictures.Count) map pictures in research\dump\map" }
$pictures | Copy-Item -Destination (Join-Path $mod 'research\dump\map')
& (Join-Path $work 'port-changes\port-changes.ps1') save -Port $Port | Out-Null
foreach ($file in 'archipelago.patch', 'base-commit.txt') { Copy-Item (Join-Path $work "port-changes\$file") (Join-Path $mod 'source') }
Copy-Item (Join-Path $PSScriptRoot 'src'), (Join-Path $PSScriptRoot 'build.ps1'), (Join-Path $PSScriptRoot 'mod.json') (Join-Path $mod 'source\mod') -Recurse
[IO.File]::WriteAllText((Join-Path $mod 'source\README.txt'), "This version of the port is github.com/saulob/god-of-war-sons-of-sparta-pc at the commit in base-commit.txt, with archipelago.patch on top (GPL-2.0-or-later). mod\ is the source of randomizer.dll.`n")
Copy-Item (Join-Path $PSScriptRoot 'TESTERS.md') (Join-Path $top 'READ ME FIRST.txt')
Copy-Item (Join-Path $PSScriptRoot 'Open tracker.cmd') $top

& py -3.13 (Join-Path $work 'randomizer\bundle.py') $top
if ($LASTEXITCODE) { throw 'The package is not good; the reason is above' }
