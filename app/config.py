import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'dev-key')
    DEBUG = False
    TESTING = False

    DATA_FOLDER = 'data'
    RESULTS_FOLDER = 'data/results'
    PROCESSED_FOLDER = 'data/processed'
    EXPORTS_FOLDER = 'data/exports'
    UPLOAD_FOLDER = 'uploads'

    MAX_RESULTS_LIMIT = int(os.getenv('MAX_RESULTS_LIMIT', 1000))
    MAX_UPLOAD_SIZE = 50 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'csv', 'txt', 'pdf'}

    # Scraper
    SCRAPER_HEADLESS = os.getenv('SCRAPER_HEADLESS', 'True') == 'True'
    SCRAPER_SLOW_MO = int(os.getenv('SCRAPER_SLOW_MO', 0))

    # Email
    SMTP_EMAIL = os.getenv('SMTP_EMAIL')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')
    SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 587))

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
