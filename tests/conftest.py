"""Test settings: dummy values so modules that read app.core.config can be
imported without a .env file or a database. Real environment variables win."""

import os

for key, value in {
    "DB_HOST": "localhost",
    "DB_PORT": "3306",
    "DB_USER": "test",
    "DB_PASSWORD": "test",
    "DB_NAME": "test",
    "SECRET_KEY": "test-secret",
    "ALGORITHM": "HS256",
    "ACCESS_TOKEN_EXPIRE_MINUTES": "15",
    "REFRESH_TOKEN_EXPIRE_DAYS": "7",
    "SMTP_HOST": "localhost",
    "SMTP_PORT": "25",
    "SMTP_USER": "test",
    "SMTP_PASS": "test",
    "OTP_EXPIRE_MINUTES": "5",
}.items():
    os.environ.setdefault(key, value)
