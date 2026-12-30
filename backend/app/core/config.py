from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Folder root backend (satu tingkat di atas folder app/)
BASE_DIR = Path(__file__).resolve().parents[2]


# Kumpulan pengaturan aplikasi (nilainya bisa ditimpa lewat file .env)
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"), extra="ignore")

    PROJECT_NAME: str = "Kostopia"
    PROJECT_VERSION: str = "1.0.0"

    # Alamat koneksi ke database PostgreSQL
    DATABASE_URL: str = "postgresql://postgres:dwp@localhost:5432/kostopia"

    # Pengaturan token login (JWT): kunci rahasia wajib dari .env (min. 32 karakter),
    # algoritma, dan masa berlaku (menit)
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Daftar origin yang diizinkan CORS, dipisah koma. Hindari "*" di produksi.
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost,capacitor://localhost"

    # Folder penyimpanan file unggahan & batas ukurannya (MB)
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_UPLOAD_MB: int = 5

    @field_validator("SECRET_KEY")
    @classmethod
    def validasi_secret_key(cls, value: str) -> str:
        if len(value.strip()) < 32 or value.strip().startswith("GANTI_"):
            raise ValueError("SECRET_KEY minimal 32 karakter dan wajib diganti dari contoh .env")
        return value

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES")
    @classmethod
    def validasi_masa_berlaku(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES harus lebih dari 0")
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


# Objek settings yang diimpor oleh file lain
settings = Settings()
