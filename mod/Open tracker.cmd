@echo off
rem Opens the tracker of the randomizer again. It has its own window: close that to stop it.
set "SOS_BIN=%~dp0."
start "Sons of Sparta tracker" "%~dp0mods\randomizer\python\python.exe" -E "%~dp0mods\randomizer\randomizer\tracker.py" --user "%~dp0user\mods\randomizer"
