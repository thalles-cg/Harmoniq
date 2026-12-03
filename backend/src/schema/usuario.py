from pydantic import BaseModel, ConfigDict

class UsuarioBase(BaseModel):
  nome: str
  email: str

class UsuarioCreate(UsuarioBase):
  senha: str

class UsuarioResponse(UsuarioBase):
  id: int
  papel: str

  model_config = ConfigDict(from_attributes=True)

class UsuarioAcordeResponse(BaseModel):
  id: int
  nome_cifra: str

  model_config = ConfigDict(from_attributes=True)