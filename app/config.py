"""
Configurações da aplicação carregadas de variáveis de ambiente (.env).

Usa pydantic-settings para validar e tipar as configs. Em produção, estas
variáveis viriam de um cofre (AWS Secrets Manager, por exemplo).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Banco de dados
    database_url: str = "sqlite:///./local.db"

    # Pipefy (modo dry_run por padrão — sem chamada HTTP real)
    pipefy_api_url: str = "https://api.pipefy.com/graphql"
    pipefy_api_token: str = "fake-token"
    pipefy_pipe_id: str = "123456789"

    # IDs dos campos no Pipefy (em produção, viriam do pipe real)
    pipefy_field_id_nome: str = "nome_cliente"
    pipefy_field_id_email: str = "email_cliente"
    pipefy_field_id_valor_patrimonio: str = "valor_patrimonio"
    pipefy_field_id_status: str = "status_processamento"
    pipefy_field_id_prioridade: str = "prioridade"

    # Quando True, o PipefyClient apenas loga a mutation sem fazer HTTP real.
    pipefy_dry_run: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


def get_settings() -> Settings:
    return Settings()
