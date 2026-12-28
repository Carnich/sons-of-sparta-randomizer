# Builds our mod into one library and puts it, with its mod.json, in the mods folder next to the game:
#   .\mod\build.ps1                 into the test build of the port
#   .\mod\build.ps1 -To D:\Game     into another copy of the game
# The library holds everything it needs, so it also works in the released port, which has no MSYS2.
param([string]$Port, [string]$Msys = $(if ($env:MSYS2_ROOT) { $env:MSYS2_ROOT } else { 'C:\msys64' }), [string]$To)
$ErrorActionPreference = 'Stop'
if (-not $Port) { $Port = Join-Path (Split-Path $PSScriptRoot) 'port' }
if (-not $To) { $To = Join-Path $Port 'build\cmake\clang64\bin' }
$bin = Join-Path $Msys 'clang64\bin'
$env:PATH = "$bin;$env:PATH"
$source = Join-Path $PSScriptRoot 'src'
$folder = Join-Path $To 'mods\randomizer'
$objects = Join-Path $PSScriptRoot 'build'
New-Item -ItemType Directory -Force $folder, $objects | Out-Null
$flags = '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-I', $source, '-I', (Join-Path $Port 'src')
$jobs = foreach ($file in (Get-ChildItem $source -Filter '*.cpp').FullName + @('sos_cheat_patch.c', 'sos_reveal_full_map.c', 'sos_reveal_map_points.c' | ForEach-Object { Join-Path $Port "src\$_" })) {
    $cpp = $file.EndsWith('.cpp')
    $object = Join-Path $objects ([IO.Path]::GetFileNameWithoutExtension($file) + '.o')
    $words = @($flags) + $(if ($cpp) { '-std=c++20' } else { '-std=c11' }) + '-c' + $file + '-o' + $object
    $line = ($words | ForEach-Object { '"' + $_ + '"' }) -join ' '
    $run = Start-Process (Join-Path $bin $(if ($cpp) { 'clang++.exe' } else { 'clang.exe' })) $line -NoNewWindow -PassThru
    $null = $run.Handle  # or ExitCode stays empty
    [pscustomobject]@{ Run = $run; Object = $object; File = $file }
}
foreach ($job in $jobs) {
    $job.Run.WaitForExit()
    if ($job.Run.ExitCode) { throw "$($job.File) does not compile" }
}
$library = Join-Path $folder 'randomizer.dll'
& (Join-Path $bin 'clang++.exe') -shared -static -pthread @($jobs.Object) -o $library
if ($LASTEXITCODE) { throw 'The library could not be linked. Is the game still open?' }
Copy-Item (Join-Path $PSScriptRoot 'mod.json') $folder -Force
# What makes the seeds: Python and our script, from this folder (sos_ap_mod.cpp). A mod for others needs both inside its own folder; paths may be relative to it.
$python = & py -3.13 -c 'import sys; print(sys.executable)'
if (-not $python) { throw 'Python 3.13 was not found' }
[IO.File]::WriteAllText((Join-Path $folder 'generator.txt'), "$python`n$(Join-Path (Split-Path $PSScriptRoot) 'randomizer\start.py')`n")
"Built $library"
