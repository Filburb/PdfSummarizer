from flask import Flask
from flask_cors import CORS

def create_app():
    app = Flask(__name__)
    CORS(app) 
    
    # 1. Import Blueprint yang baru dibuat
    from app.api.routes import api_bp
    
    # 2. Daftarkan Blueprint dengan awalan URL '/api/v1'
    # Jadi nanti aksesnya: http://localhost:5000/api/v1/summarize
    app.register_blueprint(api_bp, url_prefix='/api/v1')

    @app.route('/')
    def home():
        return {"status": "Server Berjalan!", "message": "Backend Siap."}

    return app