from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class SolicitacaoMusicaAcordeCreate(BaseModel):
    acorde_id: int
    nota_baixo_id: int | None = None

class SolicitacaoMusicaCreate(BaseModel):
    titulo: str = Field(min_length=1, max_length=255)
    artista_nome: str = Field(min_length=1, max_length=255)
    letra: str = Field(min_length=1)
    tom: str | None = Field(default=None, max_length=3)
    acordes: list[SolicitacaoMusicaAcordeCreate] = Field(min_length=1)

class SolicitanteResponse(BaseModel):
    id: int
    nome: str
    email: str

    model_config = ConfigDict(from_attributes=True)

class AcordeResumoResponse(BaseModel):
    id: int
    nome_cifra: str

    model_config = ConfigDict(from_attributes=True)

class NotaResumoResponse(BaseModel):
    id: int
    nome: str

    model_config = ConfigDict(from_attributes=True)

class SolicitacaoAcordeResponse(BaseModel):
    posicao: int
    acorde_id: int
    nota_baixo_id: int | None
    acorde: AcordeResumoResponse
    nota_baixo: NotaResumoResponse | None

    model_config = ConfigDict(from_attributes=True)

class SolicitacaoMusicaResponse(BaseModel):
    id: int
    titulo: str
    artista_nome: str
    letra: str
    tom: str | None

    status: str
    motivo_rejeicao: str | None

    data_envio: datetime
    data_avaliacao: datetime | None

    usuario: SolicitanteResponse
    acordes: list[SolicitacaoAcordeResponse]

    model_config = ConfigDict(from_attributes=True)