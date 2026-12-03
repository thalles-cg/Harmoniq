from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, StrictInt


class SolicitacaoAcordeCreate(BaseModel):
    nome_cifra: str = Field(min_length=1, max_length=50)


class SolicitacaoAcordeAprovacao(BaseModel):
    codigo: str = Field(min_length=1, max_length=30)
    sufixo: str = Field(max_length=20)
    nome: str = Field(min_length=1, max_length=100)
    descricao: str = Field(min_length=1, max_length=500)
    intervalos: list[StrictInt] = Field(min_length=2)


class SolicitacaoAcordeRejeicao(BaseModel):
    motivo: str = Field(min_length=1, max_length=1000)


class SolicitanteResponse(BaseModel):
    id: int
    nome: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class SolicitacaoAcordeResponse(BaseModel):
    id: int
    nome_cifra: str
    status: str
    motivo_rejeicao: str | None
    data_envio: datetime
    data_avaliacao: datetime | None
    usuario: SolicitanteResponse

    model_config = ConfigDict(from_attributes=True)