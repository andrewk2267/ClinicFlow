import os
from functools import lru_cache
from pathlib import Path


class Settings:
    app_name: str = "ClinicFlow"
    base_dir: Path = Path(__file__).resolve().parent.parent.parent
    template_dir: Path = base_dir / "app" / "templates"
    static_dir: Path = base_dir / "app" / "static"
    vercel_environment: bool = os.getenv("VERCEL", "") == "1"
    secret_key: str = os.getenv("SECRET_KEY", "change-me-in-production")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "sqlite:////tmp/clinicflow.db" if vercel_environment else "sqlite:///./clinicflow.db",
    )
    auto_init_schema: bool = os.getenv("AUTO_INIT_SCHEMA", "0" if vercel_environment else "1") == "1"
    enable_demo_seed: bool = os.getenv("ENABLE_DEMO_SEED", "1") == "1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
