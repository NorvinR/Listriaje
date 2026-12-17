@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creando entorno virtual e instalando Django...
  python -m venv .venv
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

".venv\Scripts\python.exe" manage.py migrate --noinput
echo.
echo Listriaje: abre http://127.0.0.1:8000/ en el navegador.
echo Para parar el servidor: Ctrl+C.
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
