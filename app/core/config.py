import os
from urllib.parse import quote_plus, urlparse, urlunparse
from dotenv import load_dotenv

load_dotenv()

class Settings:
    PROJECT_NAME: str = "Divine Backend API"
    PROJECT_VERSION: str = "1.0.0"

     # ==========================
    # Razorpay Configuration
    # ==========================
    RAZORPAY_KEY_ID: str = os.getenv("RAZORPAY_KEY_ID", "")
    RAZORPAY_KEY_SECRET: str = os.getenv("RAZORPAY_KEY_SECRET", "")


    # CORS origins setting
    BACKEND_CORS_ORIGINS: list[str] = [
        origin.strip() 
        for origin in os.getenv("BACKEND_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000").split(",") 
        if origin.strip()
    ]

    # JWT Authentication configuration
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    @property
    def DATABASE_URL(self) -> str:
        # Load from .env
        db_url = os.getenv("DATABASE_URL")
        if not db_url:
            # Fallback default
            user = os.getenv("POSTGRES_USER", "postgres")
            password = quote_plus(os.getenv("POSTGRES_PASSWORD", "adarsh@2003"))
            server = os.getenv("POSTGRES_SERVER", "localhost")
            port = os.getenv("POSTGRES_PORT", "5432")
            db = os.getenv("POSTGRES_DB", "divine_db")
            return f"postgresql://{user}:{password}@{server}:{port}/{db}"
        
        # If DATABASE_URL is provided, safely parse and encode the password if it's not already encoded
        try:
            parsed = urlparse(db_url)
            if parsed.password:
                # urlparse automatically decodes the password component. 
                # We quote it to ensure special characters like '@' are safely encoded in the connection string.
                encoded_password = quote_plus(parsed.password)
                username = parsed.username or ""
                hostname = parsed.hostname or ""
                port = f":{parsed.port}" if parsed.port else ""
                netloc = f"{username}:{encoded_password}@{hostname}{port}"
                return urlunparse((
                    parsed.scheme,
                    netloc,
                    parsed.path,
                    parsed.params,
                    parsed.query,
                    parsed.fragment
                ))
        except Exception:
            pass
            
        return db_url

settings = Settings()

