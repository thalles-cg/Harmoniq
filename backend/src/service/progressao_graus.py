from sqlalchemy.orm import Session
from src.model import Acorde, Nota

GRAUS_MAIOR = {
    0: "I",
    1: "bII",
    2: "II",
    3: "bIII",
    4: "III",
    5: "IV",
    6: "#IV",
    7: "V",
    8: "bVI",
    9: "VI",
    10: "bVII",
    11: "VII",
}

GRAUS_MENOR = {
    0: "i",
    1: "bII",
    2: "ii",
    3: "III",
    4: "#III",
    5: "iv",
    6: "#IV",
    7: "v",
    8: "VI",
    9: "#VI",
    10: "VII",
    11: "#VII",
}

EQUIVALENCIAS_BEMOL = {
    "Db": "C#",
    "Eb": "D#",
    "Gb": "F#",
    "Ab": "G#",
    "Bb": "A#",
}

CODIGOS_QUALIDADE_VALIDOS = {
    "min",
    "maj",
    "dim",
    "aug",
    "min6",
    "maj6",
    "min7",
    "minmaj7",
    "maj7",
    "7",
    "dim7",
    "hdim7",
    "sus2",
    "sus4",
    "power",
    "9",
    "min9",
}

QUALIDADES_MENORES = {
    "min",
    "dim",
    "min6",
    "min7",
    "minmaj7",
    "dim7",
    "hdim7",
    "min9",
}

SUFIXOS_QUALIDADE = {
    "dim": "°",
    "dim7": "°",
    "hdim7": "ø",
    "aug": "+",
    "sus2": "sus2",
    "sus4": "sus4",
    "power": "5",
}


def ajustar_grau(
    grau: str,
    codigo_qualidade: str,
) -> str | None:
    """
    Ajusta o grau romano conforme o código da qualidade do acorde.

    Retorna None se o código da qualidade não for reconhecido.
    """
    if codigo_qualidade not in CODIGOS_QUALIDADE_VALIDOS:
        return None

    if grau.startswith(("b", "#")):
        acidente = grau[0]
        numeral = grau[1:]
    else:
        acidente = ""
        numeral = grau

    if codigo_qualidade in QUALIDADES_MENORES:
        numeral = numeral.lower()
    else:
        numeral = numeral.upper()

    sufixo = SUFIXOS_QUALIDADE.get(
        codigo_qualidade,
        "",
    )

    return acidente + numeral + sufixo


def converter_para_grau(
    db: Session,
    nome_cifra: str,
    tom: str | None,
) -> str | None:
    """
    Converte uma cifra em grau romano considerando a tonalidade
    e a qualidade cadastrada do acorde.

    Retorna None quando não for possível realizar a conversão.
    """
    if not tom:
        return None

    tom_limpo = tom.strip()

    if not tom_limpo:
        return None

    eh_menor_tom = tom_limpo.endswith("m")

    nome_tonica = (
        tom_limpo[:-1]
        if eh_menor_tom
        else tom_limpo
    )

    nome_tonica = EQUIVALENCIAS_BEMOL.get(
        nome_tonica,
        nome_tonica,
    )

    nota_tom = (
        db.query(Nota)
        .filter(Nota.nome == nome_tonica)
        .first()
    )

    if nota_tom is None:
        return None

    acorde = (
        db.query(Acorde)
        .filter(Acorde.nome_cifra == nome_cifra)
        .first()
    )

    if (
        acorde is None
        or acorde.nota_fundamental is None
        or acorde.qualidade_acorde is None
    ):
        return None

    codigo_qualidade = acorde.qualidade_acorde.codigo

    if codigo_qualidade not in CODIGOS_QUALIDADE_VALIDOS:
        return None

    intervalo = (
        acorde.nota_fundamental.pitch_class
        - nota_tom.pitch_class
    ) % 12

    tabela_graus = (
        GRAUS_MENOR
        if eh_menor_tom
        else GRAUS_MAIOR
    )

    grau_base = tabela_graus.get(intervalo)

    if grau_base is None:
        return None

    return ajustar_grau(
        grau_base,
        codigo_qualidade,
    )


def gerar_progressao_relativa(
    db: Session,
    acordes: list[str],
    tom: str | None,
) -> str | None:
    """
    Gera a progressão relativa de uma música.

    Todos os acordes precisam ser convertidos com sucesso.
    Caso contrário, retorna None para evitar progressões incompletas.
    """
    if not acordes or not tom or not tom.strip():
        return None

    graus = []

    for nome_cifra in acordes:
        grau = converter_para_grau(
            db,
            nome_cifra,
            tom,
        )

        if grau is None:
            return None

        graus.append(grau)

    return " ".join(graus)