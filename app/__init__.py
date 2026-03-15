import os
from flask import Flask
from .routes import init_app_routes

def create_app():
    app = Flask(__name__)

    # Configure upload folder
    app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'app/static/img')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB 파일 업로드 허용

    # Initialize routes
    init_app_routes(app)

    return app
