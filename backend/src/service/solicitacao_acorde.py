import re

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from src.model.usuario import Usuario
from src.model.acorde import Acorde
from src.model.acorde_nota import AcordeNota
from src.model.nota import Nota
from src.model.qualidade_acorde import QualidadeAcorde
from src.model.solicitacao_acorde import SolicitacaoAcorde
from src.schema.solicitacao_acorde import (
    SolicitacaoAcordeCreate,
    SolicitacaoAcordeAprovacao,
)
from src.service.normalizacao_acorde import (
    interpretar_acorde_solicitacao,
    normalizar_cifra_solicitacao,
)

NOMES_NOTAS = {
    "C": "Dó",
    "C#": "Dó Sustenido",
    "D": "Ré",
    "D#": "Ré Sustenido",
    "E": "Mi",
    "F": "Fá",
    "F#": "Fá Sustenido",
    "G": "Sol",
    "G#": "Sol Sustenido",
    "A": "Lá",
    "A#": "Lá Sustenido",
    "B": "Si",
}

def criar_solicitacao(
    db: Session,
    usuario_id: int,
    dados: SolicitacaoAcordeCreate,
) -> SolicitacaoAcorde:

    usuario = db.query(Usuario).filter(
        Usuario.id == usuario_id
    ).first()

    if usuario is None:
        raise LookupError("Usuário não encontrado.")

    nome_cifra = dados.nome_cifra.strip()

    if not nome_cifra:
        raise ValueError("A cifra é obrigatória.")

    interpretacao = interpretar_acorde_solicitacao(nome_cifra)

    if interpretacao is None:
        raise ValueError(
            "Não foi possível identificar a cifra informada."
        )

    cifra_normalizada = normalizar_cifra_solicitacao(nome_cifra)

    if cifra_normalizada is None:
        raise ValueError(
            "Não foi possível normalizar a cifra informada."
        )

    acorde_existente = db.query(Acorde).filter(
        func.lower(Acorde.nome_cifra) == cifra_normalizada.lower()
    ).first()

    if acorde_existente is not None:
        raise ValueError("Este acorde já existe no catálogo.")

    solicitacoes_pendentes = db.query(SolicitacaoAcorde).filter(
        SolicitacaoAcorde.status == "PENDENTE"
    ).all()

    for solicitacao in solicitacoes_pendentes:
        cifra_pendente = normalizar_cifra_solicitacao(
            solicitacao.nome_cifra
        )

        if (
            cifra_pendente is not None
            and cifra_pendente.lower() == cifra_normalizada.lower()
        ):
            raise ValueError(
                "Já existe uma solicitação pendente para este acorde."
            )

    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario_id,
        nome_cifra=nome_cifra,
        status="PENDENTE",
    )

    try:
        db.add(solicitacao)
        db.commit()
        db.refresh(solicitacao)
        return solicitacao
    except Exception:
        db.rollback()
        raise

def listar_solicitacoes_usuario(
    db: Session,
    usuario_id: int,
) -> list[SolicitacaoAcorde]:
    return (
        db.query(SolicitacaoAcorde)
        .options(joinedload(SolicitacaoAcorde.usuario))
        .filter(SolicitacaoAcorde.usuario_id == usuario_id)
        .order_by(SolicitacaoAcorde.data_envio.desc())
        .all()
    )

def listar_todas_solicitacoes(
    db: Session,
) -> list[SolicitacaoAcorde]:
    return (
        db.query(SolicitacaoAcorde)
        .options(joinedload(SolicitacaoAcorde.usuario))
        .order_by(SolicitacaoAcorde.data_envio.desc())
        .all()
    )

def buscar_solicitacao(
    db: Session,
    solicitacao_id: int,
    usuario_id: int,
) -> SolicitacaoAcorde | None:
    return (
        db.query(SolicitacaoAcorde)
        .options(joinedload(SolicitacaoAcorde.usuario))
        .filter(
            SolicitacaoAcorde.id == solicitacao_id,
            SolicitacaoAcorde.usuario_id == usuario_id,
        )
        .first()
    )

def aprovar_solicitacao(
    db: Session,
    solicitacao_id: int,
    dados: SolicitacaoAcordeAprovacao,
) -> SolicitacaoAcorde:
    try:
        solicitacao = (
            db.query(SolicitacaoAcorde)
            .filter(SolicitacaoAcorde.id == solicitacao_id)
            .with_for_update()
            .first()
        )

        if solicitacao is None:
            raise LookupError("Solicitação não encontrada.")

        if solicitacao.status != "PENDENTE":
            raise ValueError(
                "Esta solicitação já foi avaliada."
            )

        interpretacao = interpretar_acorde_solicitacao(
            solicitacao.nome_cifra
        )

        if interpretacao is None:
            raise ValueError(
                "Não foi possível interpretar a cifra solicitada."
            )

        nome_fundamental, sufixo_cifra = interpretacao

        codigo = dados.codigo.strip()
        sufixo = dados.sufixo.strip()
        nome = dados.nome.strip()
        descricao = dados.descricao.strip()
        intervalos = dados.intervalos

        if not re.fullmatch(r"[a-z0-9_]+", codigo):
            raise ValueError(
                "O código deve conter apenas letras minúsculas, números e underline."
            )

        if not nome:
            raise ValueError("O nome da qualidade é obrigatório.")

        if not descricao:
            raise ValueError("A descrição da qualidade é obrigatória.")

        # Compara as cifras depois de normalizar seus sufixos.
        # Exemplo: A7(4) e A7sus4 representam a mesma qualidade.
        cifra_solicitada = normalizar_cifra_solicitacao(
            solicitacao.nome_cifra
        )

        cifra_informada = normalizar_cifra_solicitacao(
            nome_fundamental + sufixo
        )

        if (
            cifra_solicitada is None
            or cifra_informada is None
            or cifra_informada.lower() != cifra_solicitada.lower()
        ):
            raise ValueError(
                f"O sufixo informado ('{sufixo}') não corresponde "
                f"à cifra solicitada ('{sufixo_cifra}')."
            )

        if (
            not intervalos
            or any(
                isinstance(intervalo, bool)
                or not isinstance(intervalo, int)
                or intervalo < 0
                or intervalo > 24
                for intervalo in intervalos
            )
        ):
            raise ValueError(
                "Os intervalos devem ser números inteiros entre 0 e 24."
            )

        if 0 not in intervalos:
            raise ValueError(
                "A qualidade precisa incluir o intervalo 0, correspondente à fundamental."
            )

        classes_intervalos = {
            intervalo % 12 for intervalo in intervalos
        }

        if len(classes_intervalos) != len(intervalos):
            raise ValueError(
                "A qualidade não pode possuir intervalos que representem a mesma nota."
            )

        qualidade_existente = db.query(QualidadeAcorde).filter(
            (QualidadeAcorde.codigo == codigo)
            | (QualidadeAcorde.sufixo == sufixo)
        ).first()

        if qualidade_existente is not None:
            raise ValueError(
                "Já existe uma qualidade cadastrada com esse código ou sufixo."
            )

        notas = db.query(Nota).all()

        notas_por_nome = {
            nota.nome: nota for nota in notas
        }

        notas_por_pitch = {
            nota.pitch_class: nota for nota in notas
        }

        if len(notas_por_nome) != 12 or len(notas_por_pitch) != 12:
            raise ValueError(
                "É necessário possuir as 12 notas musicais cadastradas."
            )

        if nome_fundamental not in notas_por_nome:
            raise ValueError(
                f"A nota fundamental '{nome_fundamental}' não existe."
            )

        nomes_acordes = [
            nome_nota + sufixo
            for nome_nota in NOMES_NOTAS
        ]

        acordes_existentes = db.query(Acorde).filter(
            Acorde.nome_cifra.in_(nomes_acordes)
        ).all()

        if acordes_existentes:
            nomes_existentes = ", ".join(
                acorde.nome_cifra
                for acorde in acordes_existentes
            )

            raise ValueError(
                "Não foi possível cadastrar a qualidade porque "
                f"alguns acordes já existem: {nomes_existentes}."
            )

        qualidade = QualidadeAcorde(
            codigo=codigo,
            sufixo=sufixo,
            nome=nome,
            descricao=descricao,
            intervalos=intervalos,
        )

        db.add(qualidade)
        db.flush()

        novos_acordes = []
        acorde_solicitado = None

        for nome_nota, nome_extenso in NOMES_NOTAS.items():
            fundamental = notas_por_nome[nome_nota]

            pitch_classes = {
                (fundamental.pitch_class + intervalo) % 12
                for intervalo in intervalos
            }

            nome_cifra = nome_nota + sufixo

            novo_acorde = Acorde(
                nome_cifra=nome_cifra,
                nome_extenso=f"{nome_extenso} {nome}",
                nota_fundamental_id=fundamental.id,
                qualidade_id=qualidade.id,
            )

            db.add(novo_acorde)

            novos_acordes.append(
                (novo_acorde, pitch_classes)
            )

            if nome_cifra.lower() == cifra_solicitada.lower():
                acorde_solicitado = novo_acorde

        db.flush()

        if acorde_solicitado is None:
            raise ValueError(
                "Não foi possível identificar o acorde correspondente à solicitação."
            )

        solicitacao.acorde_id = acorde_solicitado.id

        for acorde, pitch_classes in novos_acordes:
            for pitch_class in pitch_classes:
                nota = notas_por_pitch[pitch_class]

                db.add(
                    AcordeNota(
                        acorde_id=acorde.id,
                        nota_id=nota.id,
                    )
                )

        solicitacao.status = "APROVADA"
        solicitacao.motivo_rejeicao = None
        solicitacao.data_avaliacao = func.now()

        db.commit()
        db.refresh(solicitacao)

        return solicitacao

    except Exception:
        db.rollback()
        raise


def rejeitar_solicitacao(
    db: Session,
    solicitacao_id: int,
    motivo: str,
) -> SolicitacaoAcorde:
    try:
        solicitacao = (
            db.query(SolicitacaoAcorde)
            .filter(SolicitacaoAcorde.id == solicitacao_id)
            .with_for_update()
            .first()
        )

        if solicitacao is None:
            raise LookupError("Solicitação não encontrada.")

        if solicitacao.status != "PENDENTE":
            raise ValueError(
                "Esta solicitação já foi avaliada."
            )

        motivo = motivo.strip()

        if not motivo:
            raise ValueError(
                "O motivo da rejeição é obrigatório."
            )

        solicitacao.status = "REJEITADA"
        solicitacao.motivo_rejeicao = motivo
        solicitacao.data_avaliacao = func.now()

        db.commit()
        db.refresh(solicitacao)

        return solicitacao

    except Exception:
        db.rollback()
        raise