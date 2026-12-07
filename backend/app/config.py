from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Parascribe"
    env: str = "dev"

    data_dir: Path = Path("./data")
    database_url: str = "sqlite:///./data/parascribe.db"
    redis_url: str = "redis://localhost:6379/0"

    max_upload_mb: int = 200
    allowed_extensions: str = ".mp3,.wav,.m4a,.mp4,.mov,.webm,.ogg,.flac"

    chunk_target_sec: float = 45.0
    chunk_max_sec: float = 90.0
    chunk_min_sec: float = 12.0
    chunk_overlap_sec: float = 1.0
    silence_noise_db: float = -35.0
    silence_min_dur: float = 0.35

    whisper_model: str = "small"
    whisper_device: str = "auto"
    whisper_compute_type: str = "int8"
    whisper_cpu_threads: int = 4
    whisper_beam_size: int = 5

    transcriber: str = "faster-whisper"
    tasks_eager: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="PARASCRIBE_",
        extra="ignore",
    )

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {item.strip().lower() for item in self.allowed_extensions.split(",") if item.strip()}

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


settings = Settings()
