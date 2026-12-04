@echo off
cd /d "%~dp0field-book"
set "PY=python"
start "FlyPath field book" "%PY%" "%~dp0field-book\field_server.py"
ping -n 3 127.0.0.1 >nul
start "" "http://127.0.0.1:8766/?job=survey"
