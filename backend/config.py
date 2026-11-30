import os
from urllib.parse import urlparse
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # PostgreSQL Configuration
    sql_host: str = "localhost"
    sql_user: str = "postgres"
    sql_password: str = ""
    sql_db_name: str = "postgres"
    sql_port: int = 5432

    # Gemini API Configuration
    gemini_api_key: str = ""

    # Embedding Service Configuration
    embedding_model: str = "gemini-embedding-2-preview"
    embedding_dimensions: int = 768

    # Extraction Service Configuration
    extraction_model: str = "gemini-2.5-flash"

    # Firebase Configuration
    firebase_project_id: str = ""
    firebase_credentials_path: str = ""

    # Server Configuration
    port: int = 3000
    host: str = "0.0.0.0"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def database_url(self) -> str:
        user = self.sql_user
        password = self.sql_password
        host = self.sql_host
        port = self.sql_port
        dbname = self.sql_db_name
        return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{dbname}"

    @property
    def conn_info(self) -> str:
        return f"host={self.sql_host} port={self.sql_port} user={self.sql_user} password={self.sql_password} dbname={self.sql_db_name} connect_timeout=2"


# Resolve database settings from DATABASE_URL if provided
db_url = os.environ.get("DATABASE_URL")
default_host = os.environ.get("SQL_HOST", "localhost")
default_user = os.environ.get("SQL_USER", "postgres")
default_password = os.environ.get("SQL_PASSWORD", "")
default_dbname = os.environ.get("SQL_DB_NAME", "postgres")
default_port = int(os.environ.get("SQL_PORT", "5432"))

if db_url:
    try:
        parsed = urlparse(db_url)
        if parsed.hostname:
            default_host = parsed.hostname
        if parsed.username:
            default_user = parsed.username
        if parsed.password:
            default_password = parsed.password
        if parsed.path and len(parsed.path) > 1:
            default_dbname = parsed.path.lstrip("/")
        if parsed.port:
            default_port = parsed.port
    except Exception as e:
        print(f"[Config] Note parsing DATABASE_URL: {e}")

settings = Settings(
    sql_host=default_host,
    sql_user=default_user,
    sql_password=default_password,
    sql_db_name=default_dbname,
    sql_port=default_port,
    gemini_api_key=os.environ.get("GEMINI_API_KEY", ""),
    firebase_project_id=os.environ.get("FIREBASE_PROJECT_ID", ""),
    firebase_credentials_path=os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", ""),
    port=int(os.environ.get("PORT", "3000")),
)
