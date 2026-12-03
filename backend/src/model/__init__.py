from .album import Album
from .acorde import Acorde
from .acorde_nota import AcordeNota
from .artista import Artista
from .favorito import Favorito
from .genero import Genero
from .musica import Musica
from .musica_acorde import MusicaAcorde
from .musica_artista import MusicaArtista
from .musica_genero import MusicaGenero
from .nota import Nota
from .usuario import Usuario
from .usuario_acorde import UsuarioAcorde
from .musica_interrupcao import MusicaInterrupcao
from .solicitacao_musica import SolicitacaoMusica
from .solicitacao_musica_acorde import SolicitacaoMusicaAcorde
from .solicitacao_acorde import SolicitacaoAcorde
from src.model.qualidade_acorde import QualidadeAcorde

__all__ = [
  "Album",
  "Acorde",
  "AcordeNota",
  "Artista",
  "Favorito",
  "Genero",
  "Musica",
  "MusicaAcorde",
  "MusicaArtista",
  "MusicaGenero",
  "MusicaInterrupcao",
  "Nota",
  "Usuario",
  "UsuarioAcorde",
  "SolicitacaoMusica",
  "SolicitacaoMusicaAcorde",
  "SolicitacaoAcorde",
  "QualidadeAcorde"
]