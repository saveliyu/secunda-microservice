from pathlib import Path
from pydantic import BaseModel, PostgresDsn, computed_field, AmqpDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class ApiConfig(BaseModel):
    key: str


class RunConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000


class DataBaseConfig(BaseModel):
    host: str
    port: int = 5432
    name: str
    user: str
    password: str

    pool_size: int = 5
    max_overflow: int = 10
    echo: bool = False
    echo_pool: bool = False

    @computed_field
    @property
    def url(self) -> PostgresDsn:
        return PostgresDsn.build(
            scheme="postgresql+asyncpg",
            username=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
            path=self.name,
        )


class FastStreamConfig(BaseModel):
    rabbitmq_url: AmqpDsn = "amqp://guest:guest@rabbitmq:5672/"



class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent.parent.parent / ".env",
        env_nested_delimiter="__",
    )

    run: RunConfig = RunConfig()
    api: ApiConfig
    db: DataBaseConfig
    faststream: FastStreamConfig = FastStreamConfig()



settings = Settings()
