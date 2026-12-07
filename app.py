# app.py - Ne lance RIEN tout seul
# Render cherche "app" ici si Start Command = gunicorn
from main import flask_app as app

if __name__ == "__main__":
    from main import main
    main()
