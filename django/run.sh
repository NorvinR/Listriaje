#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
  echo "Creando entorno virtual e instalando Django..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi

.venv/bin/python manage.py migrate --noinput
echo
echo "Listriaje: abre http://127.0.0.1:8000/ en el navegador."
echo "Para parar el servidor: Ctrl+C."
.venv/bin/python manage.py runserver 127.0.0.1:8000
