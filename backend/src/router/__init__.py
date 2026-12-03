from fastapi import APIRouter
from .health import router as health_router
from .nota import router as nota_router
from .acorde import router as acorde_router
from .musica import router as musica_router
from .usuario import router as usuario_router
from .autenticacao import router as autenticacao_router
from .transcricao import router as transcricao_router
from .solicitacao_musica import router as solicitacao_musica_router
from .solicitacao_acorde import router as solicitacao_acorde_router

router = APIRouter()

router.include_router(health_router)
router.include_router(nota_router)
router.include_router(acorde_router)
router.include_router(musica_router)
router.include_router(usuario_router)
router.include_router(autenticacao_router)
router.include_router(transcricao_router)
router.include_router(solicitacao_musica_router)
router.include_router(solicitacao_acorde_router)