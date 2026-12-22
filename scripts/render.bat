@echo off
rem Finished pictures of the Mathur Aurelis on a Windows PC. An NVIDIA RTX card is used automatically (OptiX).
rem   scripts\render.bat                               all still pictures at 1920 x 1080
rem   scripts\render.bat stills size=3840 samples=256  4K stills
rem   scripts\render.bat turntable frames=240          one full turn, one picture per frame
setlocal
cd /d "%~dp0.."
set "BLENDER="
for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender 5*") do if exist "%%D\blender.exe" set "BLENDER=%%D\blender.exe"
if not defined BLENDER (echo Blender 5 was not found in "%ProgramFiles%\Blender Foundation". & exit /b 1)
set "WHAT=%*"
if not defined WHAT set "WHAT=stills"
"%BLENDER%" -b blender\Mathur_Aurelis_Master.blend --python blender\scripts\render_final.py -- %WHAT%
