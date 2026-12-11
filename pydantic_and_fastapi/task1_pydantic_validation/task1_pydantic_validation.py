import io
import sys
from copy import deepcopy
from enum import StrEnum
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    SecretStr,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic.networks import IPvAnyAddress


class Environment(StrEnum):
    development = "development"
    staging = "staging"
    production = "production"


class Credentials(BaseModel):
    username: str = Field(min_length=3)
    password: SecretStr


class DatabaseConfig(BaseModel):
    host: IPvAnyAddress
    port: int = Field(ge=1024, le=65535)
    database_name: str = Field(min_length=3, pattern=r"^[A-Za-z0-9_]+$")
    credentials: Credentials


class RedisConfig(BaseModel):
    connection_url: str
    ttl_seconds: int = Field(ge=60, le=86400)

    @field_validator("connection_url")
    @classmethod
    def validate_connection_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
            raise ValueError("connection_url must be a valid redis:// or rediss:// URL")
        return value


class ServiceConfig(BaseModel):
    service_name: str = Field(min_length=3, max_length=50)
    environment: Environment
    debug_mode: bool
    database: DatabaseConfig
    redis: RedisConfig
    admin_emails: list[EmailStr] = Field(min_length=1, max_length=5)
    secret_key: SecretStr

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("secret_key must contain at least 32 characters")
        return value

    @model_validator(mode="after")
    def disable_debug_in_production(self) -> ServiceConfig:
        if self.environment == Environment.production:
            self.debug_mode = False
        return self


if __name__ == "__main__":
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")

    valid_config = {
        "service_name": "payment-service",
        "environment": "production",
        "debug_mode": False,
        "database": {
            "host": "192.168.1.100",
            "port": 5432,
            "database_name": "payments_db",
            "credentials": {
                "username": "admin",
                "password": "super_secret_password_123",
            },
        },
        "redis": {
            "connection_url": "redis://localhost:6379",
            "ttl_seconds": 3600,
        },
        "admin_emails": ["admin@example.com", "support@example.com"],
        "secret_key": "this_is_a_very_long_secret_key_for_jwt_signing_12345",
    }

    print("Сценарій 1: валідна конфігурація")
    try:
        config = ServiceConfig(**valid_config)
        print("✓ Валідна конфігурація успішно створена")
        print(f"  Service: {config.service_name}")
        print(f"  Environment: {config.environment.value}")
        print(f"  Debug Mode: {config.debug_mode}")
        print(f"  Database Host: {config.database.host}")
        print(f"  Password (masked): {config.database.credentials.password}")
        print(f"  Secret Key (masked): {config.secret_key}")
    except ValidationError as error:
        print(f"✗ Помилка: {error}")
    print()

    print("Сценарій 2: debug_mode=True у production")
    invalid_debug = deepcopy(valid_config)
    invalid_debug["debug_mode"] = True
    try:
        config = ServiceConfig(**invalid_debug)
        print("✓ Конфігурація створена, debug_mode автоматично виправлено")
        print(f"  Environment: {config.environment.value}")
        print(f"  Debug Mode: {config.debug_mode}")
    except ValidationError as error:
        print(f"✗ Помилка: {error}")
    print()

    print("Сценарій 3a: некоректний email в admin_emails")
    invalid_email = deepcopy(valid_config)
    invalid_email["admin_emails"] = ["not-an-email", "valid@example.com"]
    try:
        ServiceConfig(**invalid_email)
        print("✓ Конфігурація створена")
    except ValidationError as error:
        print(f"✗ Помилка валідації:\n{error}")
    print()

    print("Сценарій 3b: короткий secret_key")
    short_secret = deepcopy(valid_config)
    short_secret["secret_key"] = "too_short"
    try:
        ServiceConfig(**short_secret)
        print("✓ Конфігурація створена")
    except ValidationError as error:
        print(f"✗ Помилка валідації:\n{error}")
