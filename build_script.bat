@echo off

pip install pyinstaller

pyinstaller --onefile ^
    --name "Calibracao_Schulz" ^
    --add-data "classes.py;." ^
    --add-data "banco.sql;." ^
    --hidden-import sqlite3 ^
    --hidden-import decimal ^
    --hidden-import datetime ^
    gerador_certificado.py