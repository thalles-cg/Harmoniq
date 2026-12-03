from pydantic import BaseModel, ConfigDict

class AcordeBase(BaseModel):
  nome_cifra: str
  nome_extenso: str
  nota_fundamental_id: int
  qualidade_id: int
  notas: list[int]

class AcordeCreate(AcordeBase):
  pass

class AcordeUpdate(BaseModel):
  nome_cifra: str | None = None
  nome_extenso: str | None = None
  nota_fundamental_id: int | None = None
  qualidade_id: int | None = None
  notas: list[int] | None = None

class AcordeResponse(AcordeBase):
  id: int
  nota_fundamental: str
  model_config = ConfigDict(from_attributes=True)