@echo off
rem ===================================================================
rem  run_all (instructor, Windows) - prepare 1~10th sessions in one go
rem  7th-session way: v2 is trained until 03-12, 03-13~03-30 kept for the shadow test
rem  Python 3.12 venv (.venv312) - Python 3.15 has no pandas/scipy wheels yet
rem ===================================================================
setlocal
cd /d "%~dp0"
set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist ".venv312\Scripts\python.exe" (
  if not exist "%PYEXE%" goto :nopy
  "%PYEXE%" -m venv .venv312 || goto :err
)
call ".venv312\Scripts\activate.bat"
python -m pip install -q -r requirements.txt || goto :err
set "PYTHONPATH=%CD%\ai-server"

echo ==^> 1) generate data
python -m scripts.generate_data || goto :err
echo ==^> 2) init db
python -m scripts.init_db || goto :err
echo ==^> 3) train v1 (before the drift) - active
python -m scripts.train --from 2023-04-01 --to 2026-03-04 --version v1 --activate || goto :err
echo ==^> 4) batch prediction
python -m scripts.run_batch --from 2026-03-05 --to 2026-03-30 || goto :err
echo ==^> 5) backfill metrics, drift, KPI
python -m scripts.backfill_metrics --from 2026-03-06 --to 2026-03-31 || goto :err
echo ==^> 6) train v2 until 03-12 - standby
python -m scripts.train --from 2023-04-01 --to 2026-03-12 --version v2 --recent-months 1 --recent-factor 25 || goto :err
echo ==^> 7) shadow test and replacement judgement
python -m scripts.run_batch --from 2026-03-12 --to 2026-03-30 || goto :err
python -m scripts.backfill_metrics --from 2026-03-13 --to 2026-03-30 --skip-drift --skip-kpi || goto :err
python -m scripts.compare_models --from 2026-03-13 --to 2026-03-30
echo ==^> 8) smoke test
python -m scripts.smoke_test || goto :err
echo.
echo done - start the servers with run_7A10.bat (or each server window)
pause
goto :eof

:nopy
echo Python 3.12 not found: %PYEXE%
:err
echo.
echo *** failed - see the message above ***
pause
exit /b 1
