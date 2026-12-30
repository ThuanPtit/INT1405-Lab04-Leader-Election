@echo off
chcp 65001 > nul
title CHUONG TRINH MO PHONG BAU CHON LEADER (BULLY ALGORITHM)
cd /d "%~dp0"
echo ====================================================================
echo   DANG KHOI DONG MO PHONG BAU CHON LEADER PHAN TAN (5 NODES P1-P5)
echo ====================================================================
echo.
python bully_simulator.py
echo.
echo ====================================================================
echo   MO PHONG HOAN TAT. NHAN PHIM BAT KY DE DONG CUA SO.
echo ====================================================================
pause > nul
