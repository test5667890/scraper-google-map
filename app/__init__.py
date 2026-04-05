import os
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv
from app.config import config

def create_app(config_name='default'):
    load_dotenv()

    app = Flask(__name__)
    app.config.from_object(config[config_name])

    CORS(app)

    # Import and register blueprints
    from app.routes.main import main_bp
    from app.routes.scraper_api import scraper_api_bp
    from app.routes.results_api import results_api_bp
    from app.routes.email_api import email_api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(scraper_api_bp, url_prefix='/api/scraper')
    app.register_blueprint(results_api_bp, url_prefix='/api/results')
    app.register_blueprint(email_api_bp, url_prefix='/api/email')

    # Ensure directories exist
    os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)
    os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
    os.makedirs(app.config['EXPORTS_FOLDER'], exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs('data/queries', exist_ok=True)

    return app
