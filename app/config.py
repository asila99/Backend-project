from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_ignore_empty=True)

    database_url: str
    redis_url: str
    celery_broker_url: str
    otp_ttl_minutes: int = 5
    db_pool_size: int = Field(default=15, ge=1, le=35)

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_ttl_minutes: int = 60

    test_mode: bool = False
    default_otp_code: str | None = Field(default=None, pattern=r"^\d{6}$")

    smtp_host: str | None = None
    smtp_port: int = 465
    smtp_user: str | None = None
    smtp_password: str | None = None

    @model_validator(mode="after")
    def check_smtp_settings(self):
        if self.test_mode:
            return self
        missing = [
            name.upper()
            for name in ("smtp_host", "smtp_user", "smtp_password")
            if not getattr(self, name)
        ]
        if missing:
            raise ValueError(
                f"Не заданы {', '.join(missing)}. Заполните их или включите TEST_MODE=true"
            )
        return self


settings = Settings()
