@echo off
py -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
flask --app app seed
python app.py
pause
