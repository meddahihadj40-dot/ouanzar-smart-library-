@echo off
cd /d "%~dp0"
echo === OUANZAR SL-R1 : installation simple (Gemini + Ollama local) ===
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv || (echo Python 3.11 ou 3.12 64-bit requis & pause & exit /b 1)
)
.venv\Scripts\python.exe -m pip install -q --upgrade pip
.venv\Scripts\python.exe -m pip install -q -r requirements.txt || (echo Echec de l'installation & pause & exit /b 1)
where ollama >nul 2>nul || (echo Installation de Ollama... & winget install -e --id Ollama.Ollama)
ollama list >nul 2>nul || (echo Demarrage de Ollama... & start "" ollama serve & timeout /t 4 >nul)
ollama pull qwen2.5:3b
ollama list
set /p KEY="Cle Gemini (Entree = mode local seul) : "
set "SLR1_SETUP_GEMINI_KEY=%KEY%"
.venv\Scripts\python.exe scripts\setup_env.py
set "SLR1_SETUP_GEMINI_KEY="
echo.
.venv\Scripts\python.exe scripts\manage.py create-user admin
echo.
echo === Termine : lancement du serveur ===
call start_windows.bat
