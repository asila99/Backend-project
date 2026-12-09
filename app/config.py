from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    redis_url: str
    otp_ttl_minutes: int = 5

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_ttl_minutes: int = 60

    smtp_host: str
    smtp_port: int = 465
    smtp_user: str
    smtp_password: str


settings = Settings()
