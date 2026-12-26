@echo off
setlocal
title DomeSim - MacroAutomate
cd /d "%~dp0.."
py -3.12 -m showcase %*
if errorlevel 1 pause
