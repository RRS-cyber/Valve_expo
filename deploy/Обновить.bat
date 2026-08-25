@echo off
rem ===========================================================================
rem  Valve_expo updater.
rem  Put this file INSIDE the build folder on the share, next to valve_expo.exe.
rem  Installs to %LOCALAPPDATA%\ValveExpo (user profile, no admin needed),
rem  refreshes the desktop shortcut and launches the program.
rem  ASCII-only on purpose: cmd reads .bat in the OEM codepage, so any non-Latin
rem  text in the body would be mis-parsed. Do NOT add Cyrillic to this file.
rem ===========================================================================
setlocal

pushd "%~dp0" 2>nul || (
    echo   ERROR: cannot open the network folder:
    echo   %~dp0
    echo.
    pause
    exit /b 1
)

set "SRC=%CD%"
set "DST=%LOCALAPPDATA%\ValveExpo"

echo.
echo   Updating Valve_expo...
echo   Source: %SRC%
echo   Target: %DST%
echo.

if not exist "%SRC%\valve_expo.exe" (
    echo   ERROR: this file must be INSIDE the build folder, next to valve_expo.exe.
    goto :end
)

echo   Copying files...
robocopy "%SRC%" "%DST%" /MIR /XF db_config.json "%~nx0" /R:2 /W:2 /NFL /NDL /NP
set RC=%ERRORLEVEL%
echo   robocopy code: %RC%   ^(0-7 = OK, 8+ = error^)
if %RC% GEQ 8 (
    echo   ERROR: copy failed. Update not completed.
    goto :end
)

if not exist "%DST%\db_config.json" copy "%SRC%\db_config.json" "%DST%\db_config.json" >nul

echo   Creating desktop shortcut...
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $l=$w.CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Valve_expo.lnk'); $l.TargetPath='%DST%\valve_expo.exe'; $l.WorkingDirectory='%DST%'; $l.IconLocation='%DST%\valve_expo.exe,0'; $l.Save()"

echo.
echo   Done. Starting program...
start "" "%DST%\valve_expo.exe"

:end
popd
echo.
echo   ---- Press any key to close this window ----
pause >nul
endlocal
