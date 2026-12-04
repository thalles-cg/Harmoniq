from types import SimpleNamespace
import pytest

from src.model import Acorde, Nota
from src.service.progressao_graus import (
    converter_para_grau,
    gerar_progressao_relativa,
)


class FakeQuery:
    def __init__(self, resultados):
        self.resultados = resultados
        self.resultado = None

    def filter(self, condicao):
        valor = condicao.right.value
        self.resultado = self.resultados.get(valor)
        return self

    def first(self):
        return self.resultado


class FakeSession:
    def __init__(self, notas=None, acordes=None):
        self.notas = notas or {}
        self.acordes = acordes or {}

    def query(self, modelo):
        if modelo is Nota:
            return FakeQuery(self.notas)

        if modelo is Acorde:
            return FakeQuery(self.acordes)

        raise ValueError(f"Modelo não esperado: {modelo}")


def criar_acorde(
    nome_cifra,
    pitch_acorde,
    codigo_qualidade="maj",
):
    qualidade = (
        SimpleNamespace(codigo=codigo_qualidade)
        if codigo_qualidade is not None
        else None
    )

    return SimpleNamespace(
        nome_cifra=nome_cifra,
        nota_fundamental=(
            SimpleNamespace(pitch_class=pitch_acorde)
            if pitch_acorde is not None
            else None
        ),
        qualidade_acorde=qualidade,
    )


def criar_sessao(
    nome_cifra,
    pitch_acorde,
    tom="C",
    pitch_tom=0,
    codigo_qualidade="maj",
):
    nota = SimpleNamespace(
        nome=tom,
        pitch_class=pitch_tom,
    )

    acorde = criar_acorde(
        nome_cifra,
        pitch_acorde,
        codigo_qualidade,
    )

    return FakeSession(
        notas={tom: nota},
        acordes={nome_cifra: acorde},
    )


# ---------------------------------------------------------
# Conversão em tonalidade maior
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "intervalo, esperado",
    [
        (0, "I"),
        (1, "bII"),
        (2, "II"),
        (3, "bIII"),
        (4, "III"),
        (5, "IV"),
        (6, "#IV"),
        (7, "V"),
        (8, "bVI"),
        (9, "VI"),
        (10, "bVII"),
        (11, "VII"),
    ],
)
def test_conversao_em_tom_maior(intervalo, esperado):
    db = criar_sessao("C", intervalo)

    resultado = converter_para_grau(db, "C", "C")

    assert resultado == esperado


# ---------------------------------------------------------
# Conversão em tonalidade menor
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "intervalo, codigo_qualidade, esperado",
    [
        (0, "min", "i"),
        (1, "maj", "bII"),
        (2, "min", "ii"),
        (3, "maj", "III"),
        (4, "maj", "#III"),
        (5, "min", "iv"),
        (6, "maj", "#IV"),
        (7, "min", "v"),
        (8, "maj", "VI"),
        (9, "maj", "#VI"),
        (10, "maj", "VII"),
        (11, "maj", "#VII"),
    ],
)
def test_conversao_em_tom_menor(
    intervalo,
    codigo_qualidade,
    esperado,
):
    db = criar_sessao(
        "C",
        intervalo,
        codigo_qualidade=codigo_qualidade,
    )

    resultado = converter_para_grau(db, "C", "Cm")

    assert resultado == esperado


# ---------------------------------------------------------
# Identificação das 17 qualidades cadastradas no seed
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "nome_cifra, codigo_qualidade, esperado",
    [
        ("C", "maj", "I"),
        ("Cm", "min", "i"),
        ("Cdim", "dim", "i°"),
        ("Caug", "aug", "I+"),
        ("Cm6", "min6", "i"),
        ("C6", "maj6", "I"),
        ("Cm7", "min7", "i"),
        ("Cm(maj7)", "minmaj7", "i"),
        ("Cmaj7", "maj7", "I"),
        ("C7", "7", "I"),
        ("Cdim7", "dim7", "i°"),
        ("Cm7(b5)", "hdim7", "iø"),
        ("Csus2", "sus2", "Isus2"),
        ("Csus4", "sus4", "Isus4"),
        ("C5", "power", "I5"),
        ("C9", "9", "I"),
        ("Cm9", "min9", "i"),
    ],
)
def test_identificacao_de_todas_as_qualidades(
    nome_cifra,
    codigo_qualidade,
    esperado,
):
    db = criar_sessao(
        nome_cifra,
        0,
        codigo_qualidade=codigo_qualidade,
    )

    resultado = converter_para_grau(
        db,
        nome_cifra,
        "C",
    )

    assert resultado == esperado


# ---------------------------------------------------------
# Tonalidades com bemol
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "tom, nota_esperada, pitch",
    [
        ("Db", "C#", 1),
        ("Eb", "D#", 3),
        ("Gb", "F#", 6),
        ("Ab", "G#", 8),
        ("Bb", "A#", 10),
    ],
)
def test_tonalidades_com_bemol_sao_convertidas_para_equivalentes(
    tom,
    nota_esperada,
    pitch,
):
    db = criar_sessao(
        "C",
        pitch,
        tom=nota_esperada,
        pitch_tom=pitch,
    )

    resultado = converter_para_grau(db, "C", tom)

    assert resultado == "I"


def test_tonalidade_com_espacos_e_normalizada():
    db = criar_sessao("C", 0)

    resultado = converter_para_grau(db, "C", " C ")

    assert resultado == "I"


# ---------------------------------------------------------
# Tonalidade ausente ou inválida
# ---------------------------------------------------------


def test_tonalidade_vazia_retorna_none():
    db = FakeSession()

    resultado = converter_para_grau(db, "Am", "")

    assert resultado is None


def test_tonalidade_none_retorna_none():
    db = FakeSession()

    resultado = converter_para_grau(db, "Am", None)

    assert resultado is None


def test_tonalidade_inexistente_retorna_none():
    db = FakeSession()

    resultado = converter_para_grau(db, "C", "H")

    assert resultado is None


# ---------------------------------------------------------
# Acordes ausentes ou incompletos
# ---------------------------------------------------------


def test_acorde_inexistente_retorna_none():
    nota = SimpleNamespace(
        nome="C",
        pitch_class=0,
    )

    db = FakeSession(
        notas={"C": nota},
    )

    resultado = converter_para_grau(db, "G", "C")

    assert resultado is None


def test_acorde_sem_nota_fundamental_retorna_none():
    nota = SimpleNamespace(
        nome="C",
        pitch_class=0,
    )

    acorde = criar_acorde(
        "C",
        None,
        "maj",
    )

    db = FakeSession(
        notas={"C": nota},
        acordes={"C": acorde},
    )

    resultado = converter_para_grau(db, "C", "C")

    assert resultado is None


def test_acorde_sem_qualidade_retorna_none():
    db = criar_sessao(
        "C",
        0,
        codigo_qualidade=None,
    )

    resultado = converter_para_grau(db, "C", "C")

    assert resultado is None


def test_acorde_com_codigo_de_qualidade_inexistente_retorna_none():
    db = criar_sessao(
        "C",
        0,
        codigo_qualidade="qualidade_inexistente",
    )

    resultado = converter_para_grau(db, "C", "C")

    assert resultado is None


# ---------------------------------------------------------
# Extensões não alteram o grau
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "nome_cifra, pitch, codigo_qualidade, esperado",
    [
        ("G7", 7, "7", "V"),
        ("Am7", 9, "min7", "vi"),
        ("Cmaj7", 0, "maj7", "I"),
        ("B7", 11, "7", "VII"),
        ("Cm(maj7)", 0, "minmaj7", "i"),
        ("Cm9", 0, "min9", "i"),
    ],
)
def test_extensoes_nao_alteram_grau(
    nome_cifra,
    pitch,
    codigo_qualidade,
    esperado,
):
    db = criar_sessao(
        nome_cifra,
        pitch,
        codigo_qualidade=codigo_qualidade,
    )

    resultado = converter_para_grau(
        db,
        nome_cifra,
        "C",
    )

    assert resultado == esperado


# ---------------------------------------------------------
# Geração de progressão completa
# ---------------------------------------------------------


def test_gerar_progressao_relativa_em_tom_maior():
    acordes = ["C", "G", "Am", "F"]

    nota = SimpleNamespace(
        nome="C",
        pitch_class=0,
    )

    acordes_db = {
        "C": criar_acorde("C", 0, "maj"),
        "G": criar_acorde("G", 7, "maj"),
        "Am": criar_acorde("Am", 9, "min"),
        "F": criar_acorde("F", 5, "maj"),
    }

    db = FakeSession(
        notas={"C": nota},
        acordes=acordes_db,
    )

    resultado = gerar_progressao_relativa(
        db,
        acordes,
        "C",
    )

    assert resultado == "I V vi IV"


def test_gerar_progressao_relativa_em_tom_menor():
    acordes = ["Cm", "Ddim", "Eb", "Fm", "Gm", "Ab", "Bb"]

    nota = SimpleNamespace(
        nome="C",
        pitch_class=0,
    )

    acordes_db = {
        "Cm": criar_acorde("Cm", 0, "min"),
        "Ddim": criar_acorde("Ddim", 2, "dim"),
        "Eb": criar_acorde("Eb", 3, "maj"),
        "Fm": criar_acorde("Fm", 5, "min"),
        "Gm": criar_acorde("Gm", 7, "min"),
        "Ab": criar_acorde("Ab", 8, "maj"),
        "Bb": criar_acorde("Bb", 10, "maj"),
    }

    db = FakeSession(
        notas={"C": nota},
        acordes=acordes_db,
    )

    resultado = gerar_progressao_relativa(
        db,
        acordes,
        "Cm",
    )

    assert resultado == "i ii° III iv v VI VII"


def test_gerar_progressao_com_acorde_nao_conversivel_retorna_none():
    acordes = ["C", "G", "Cdesconhecido", "F"]

    nota = SimpleNamespace(
        nome="C",
        pitch_class=0,
    )

    acordes_db = {
        "C": criar_acorde("C", 0, "maj"),
        "G": criar_acorde("G", 7, "maj"),
        "Cdesconhecido": criar_acorde(
            "Cdesconhecido",
            0,
            "qualidade_inexistente",
        ),
        "F": criar_acorde("F", 5, "maj"),
    }

    db = FakeSession(
        notas={"C": nota},
        acordes=acordes_db,
    )

    resultado = gerar_progressao_relativa(
        db,
        acordes,
        "C",
    )

    assert resultado is None


def test_gerar_progressao_sem_tonalidade():
    db = FakeSession()

    resultado = gerar_progressao_relativa(
        db,
        ["C", "G", "Am", "F"],
        None,
    )

    assert resultado is None


def test_gerar_progressao_vazia():
    db = FakeSession()

    resultado = gerar_progressao_relativa(
        db,
        [],
        "C",
    )

    assert resultado is None