from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Dharti Agri Rentals API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_database: str = "dharti_agri_rentals"
    jwt_secret: SecretStr = SecretStr("local-development-secret-change-before-deployment")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    otp_pepper: SecretStr = SecretStr("local-development-otp-pepper-change-before-deployment")
    otp_expire_minutes: int = 5
    otp_max_attempts: int = 5
    otp_resend_cooldown_seconds: int = 60
    otp_hourly_limit: int = 5
    upload_directory: str = "private_uploads"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    bootstrap_admin_phone: str | None = None
    bootstrap_admin_password: SecretStr | None = None
    bootstrap_staff_phone: str | None = None
    bootstrap_staff_password: SecretStr | None = None
    bootstrap_owner_phone: str | None = None
    bootstrap_owner_password: SecretStr | None = None
    bootstrap_operator_phone: str | None = None
    bootstrap_operator_password: SecretStr | None = None
    public_app_url: str = "http://localhost:5173"
    invoice_link_expire_hours: int = 168
    razorpay_key_id: str | None = None
    razorpay_key_secret: SecretStr | None = None
    razorpay_webhook_secret: SecretStr | None = None

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.environment.lower() == "production":
            unsafe_secrets = (
                "local-development-secret-change-before-deployment",
                "local-development-otp-pepper-change-before-deployment",
            )
            if self.jwt_secret.get_secret_value() in unsafe_secrets:
                raise ValueError("JWT_SECRET must be set to a strong secret in production")
            if self.otp_pepper.get_secret_value() in unsafe_secrets:
                raise ValueError("OTP_PEPPER must be set to a strong secret in production")
            jwt_secret = self.jwt_secret.get_secret_value()
            otp_pepper = self.otp_pepper.get_secret_value()
            placeholders = ("replace-with-", "change-me", "local-development")
            if (
                len(jwt_secret) < 32
                or len(otp_pepper) < 32
                or jwt_secret == otp_pepper
                or jwt_secret.lower().startswith(placeholders)
                or otp_pepper.lower().startswith(placeholders)
            ):
                raise ValueError("Production JWT_SECRET and OTP_PEPPER must be different and at least 32 characters")
        if self.access_token_expire_minutes < 1:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive")
        if self.otp_expire_minutes != 5:
            raise ValueError("OTP expiry is fixed at five minutes")
        if self.otp_max_attempts != 5:
            raise ValueError("OTP verification allows exactly five attempts")
        if self.otp_resend_cooldown_seconds < 0 or self.otp_hourly_limit < 1:
            raise ValueError("OTP resend limits must be non-negative and the hourly limit positive")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()