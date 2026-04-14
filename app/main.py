from sanic import Sanic, response
from sanic_ext import Extend
from .routes.auth import auth_bp
from .routes.user import user_bp
from .routes.admin import admin_bp
from .routes.webhook import webhook_bp

def create_app() -> Sanic:
    app = Sanic("BackendApp")
    
    # Настройка расширений Sanic (для валидации и т.д.)
    Extend(app)
    
    # Регистрация чертежей (blueprints)
    app.blueprint(auth_bp)
    app.blueprint(user_bp)
    app.blueprint(admin_bp)
    app.blueprint(webhook_bp)

    @app.get("/")
    async def index(request):
        return response.json({"status": "API is running. Use /auth/login to get started."})

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
