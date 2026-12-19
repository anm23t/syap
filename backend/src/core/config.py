from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://localhost/syap"
    clickhouse_url: str = "http://localhost:8123"
    clickhouse_user: str = "default"
    clickhouse_password: str = ""
    kafka_servers: str = "localhost:9092"
    kafka_topic: str = "trips.v1"
    demo_data: bool = False
    secure_cookie: bool = False
    log_level: str = "INFO"


settings = Settings()
