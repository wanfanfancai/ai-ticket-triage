"""应用配置（12-Factor）：全部通过环境变量或 .env 注入，前缀 INQUIRY_。"""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """运行期配置。禁止在业务代码中直接读取 os.environ。"""

    model_config = SettingsConfigDict(
        env_prefix="INQUIRY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "inquiry-radar"
    app_version: str = "1.0.0"
    environment: str = "development"  # development | test | production
    api_prefix: str = "/api/v1"

    host: str = "127.0.0.1"
    port: int = 8765

    # 基础设施
    database_url: str = "sqlite:///data/inquiry_radar.db"
    data_dir: Path = PROJECT_ROOT / "data"
    seed_file: Path = PROJECT_ROOT / "data" / "inquiries.json"
    web_dir: Path = PROJECT_ROOT / "web"
    auto_migrate: bool = True
    seed_on_startup: bool = True

    # 安全
    api_key: str = ""  # 为空则关闭鉴权（仅限本地演示）
    cors_origins: str = ""  # 逗号分隔，例如 https://crm.example.com

    # 可观测性
    log_level: str = "INFO"
    log_json: bool = False

    # 可选 LLM（OpenAI 兼容协议）
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    llm_timeout_seconds: float = 20.0

    @field_validator("environment")
    @classmethod
    def _check_environment(cls, value: str) -> str:
        allowed = {"development", "test", "production"}
        if value not in allowed:
            raise ValueError(f"environment 必须是 {sorted(allowed)} 之一")
        return value

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def resolved_database_url(self) -> str:
        """把 SQLite 相对路径固定到项目根目录，避免受工作目录影响。"""
        prefix = "sqlite:///"
        if not self.database_url.startswith(prefix):
            return self.database_url
        raw = self.database_url[len(prefix):]
        if raw.startswith("/") or (len(raw) > 1 and raw[1] == ":"):
            return self.database_url
        return prefix + (PROJECT_ROOT / raw).as_posix()


@lru_cache
def get_settings() -> Settings:
    return Settings()
