@echo off
cd /d "%~dp0.."
python darkastra_app.py
if errorlevel 1 pause
