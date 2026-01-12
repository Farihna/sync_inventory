import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'default-key')
    DEBUG = os.getenv('FLASK_DEBUG', 'False') == 'True'
    PORT = int(os.getenv('FLASK_PORT', 5000))
    
    # Database
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('DB_PORT', 3306))
    DB_NAME = os.getenv('DB_NAME', 'db_inventory')
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    
    # Sync - Support Multiple VPS
    # Format: http://ip1:port,http://ip2:port,http://ip3:port
    REMOTE_VPS_URLS = os.getenv('REMOTE_VPS_URLS', 'http://localhost:5001')
    
    # Ubah jadi 5 detik sebagai backup (instant sync akan jadi primary)
    SYNC_INTERVAL = 5  # backup sync setiap 5 detik
    
    @staticmethod
    def get_remote_vps_list():
        """Parse REMOTE_VPS_URLS jadi list"""
        urls = Config.REMOTE_VPS_URLS.strip()
        if not urls:
            return []
        # Split by comma dan remove whitespace
        return [url.strip() for url in urls.split(',') if url.strip()]