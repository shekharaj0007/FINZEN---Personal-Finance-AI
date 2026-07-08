@echo off
title FinZen
cd /d "%~dp0legacy\flask-api"
echo Starting FinZen...
start "" http://127.0.0.1:5001/
python app.py
