import pytest
from src.service.normalizacao_acorde import (
    interpretar_acorde_solicitacao,
    normalizar_acorde,
    normalizar_cifra_solicitacao,
)

@pytest.mark.parametrize(
    "entrada, esperado",
    [
        # Acordes básicos
        ("C", "C"),
        ("D", "D"),
        ("E", "E"),
        ("F", "F"),
        ("G", "G"),
        ("A", "A"),
        ("B", "B"),
        ("Cm", "Cm"),
        ("Dm", "Dm"),
        ("F#m", "F#m"),
        ("Bbm", "A#m"),

        # Equivalências enarmônicas
        ("Db", "C#"),
        ("D#", "D#"),
        ("Eb", "D#"),
        ("Gb", "F#"),
        ("Ab", "G#"),
        ("Bb", "A#"),
        ("C#", "C#"),
        ("F#", "F#"),

        # Acordes maiores e menores com sétima maior
        ("C7M", "Cmaj7"),
        ("Cmaj7", "Cmaj7"),
        ("CM7", "Cmaj7"),
        ("Cm7M", "Cm(maj7)"),
        ("CmMaj7", "Cm(maj7)"),

        # Acordes meio-diminutos
        ("Em7(b5)", "Em7(b5)"),
        ("F#m7(b5)", "F#m7(b5)"),
        ("Bm7b5", "Bm7(b5)"),
        ("Cø", "Cm7(b5)"),
        ("Dø7", "Dm7(b5)"),
        ("F#m7(5-)", "F#m7(b5)"),
        ("Em7(5-)", "Em7(b5)"),
        ("Em7(5−)", "Em7(b5)"),

        # Acordes diminutos e aumentados
        ("Cdim", "Cdim"),
        ("C°", "Cdim"),
        ("Cdim7", "Cdim7"),
        ("C°7", "Cdim7"),
        ("Caug", "Caug"),
        ("C+", "Caug"),

        # Acordes suspensos
        ("Csus2", "Csus2"),
        ("Csus4", "Csus4"),
        ("C2", "Csus2"),
        ("C4", "Csus4"),
        ("A7(4)", "A7sus4"),
        ("E4(7)", "Esus4"),

        # Extensões de acordes dominantes: devem ser preservadas
        ("C7(9)", "C7(9)"),
        ("D7(11)", "D7(11)"),
        ("G7(13)", "G7(13)"),
        ("A7(b9)", "A7(b9)"),
        ("E7(#11)", "E7(#11)"),
        ("C7(#9)", "C7(#9)"),
        ("D7(b13)", "D7(b13)"),
        ("G7(9,13)", "G7(9,13)"),

        # Extensões de acordes menores: devem ser preservadas
        ("Em7(9)", "Em7(9)"),
        ("Am7(11)", "Am7(11)"),
        ("Dm7(13)", "Dm7(13)"),
        ("Cm7(b9)", "Cm7(b9)"),
        ("Bm7(#11)", "Bm7(#11)"),
        ("F#m7(9,11)", "F#m7(9,11)"),

        # Extensões que não devem ser confundidas com meio-diminutos
        ("Em7(#5)", "Em7(#5)"),
        ("Em7(b9)", "Em7(b9)"),
        ("Em7(#9)", "Em7(#9)"),
        ("Em7(b13)", "Em7(b13)"),

        # Outros sufixos conhecidos
        ("C5", "C5"),
        ("C9", "C9"),
        ("Cm9", "Cm9"),

        # Inversões
        ("D/F#", "D"),
        ("C/E", "C"),
        ("Am/C", "Am"),
        ("G/B", "G"),
        ("F#m/A", "F#m"),

        # Espaços e separadores
        (" C ", "C"),
        (" C7M ", "Cmaj7"),
        ("[C]", "C"),
        ("[Am]", "Am"),
        ("C, ", "C"),
        ("C;", "C"),
        ("C|", "C"),

        # Caracteres invisíveis
        ("C\u200b", "C"),
        ("C\u200c", "C"),
        ("C\u200d", "C"),
        ("C\u2060", "C"),

        # Sufixos desconhecidos devem ser preservados
        ("Cxyz", "Cxyz"),
        ("Cabc", "Cabc"),
        ("C7xyz", "C7xyz"),
        ("Dcustom", "Dcustom"),

        # Entradas inválidas
        ("H7", None),
        ("X", None),
        ("", None),
        ("   ", None),
        ("123", None),
    ],
)
def test_normalizar_acorde(entrada, esperado):
    assert normalizar_acorde(entrada) == esperado

@pytest.mark.parametrize(
    "entrada, esperado",
    [
        # Notas fundamentais
        ("C", ("C", "")),
        ("Db", ("C#", "")),
        ("Bbm", ("A#", "m")),
        ("F#m7", ("F#", "m7")),

        # Sufixos conhecidos preservados
        ("C7M", ("C", "7M")),
        ("Cm7M", ("C", "m7M")),
        ("Cø", ("C", "ø")),
        ("C°", ("C", "°")),

        # Sufixos desconhecidos preservados
        ("Cxyz", ("C", "xyz")),
        ("Cabc", ("C", "abc")),
        ("C7(9)", ("C", "7(9)")),

        # Inversões
        ("D/F#", ("D", "")),
        ("Am/C", ("A", "m")),

        # Espaços e caracteres invisíveis
        (" C7M ", ("C", "7M")),
        ("C\u200bmaj7", ("C", "maj7")),

        # Barra dentro de parênteses não representa inversão
        ("C7(foo/bar)", ("C", "7(foo/bar)")),
    ],
)
def test_interpretar_acorde_solicitacao(entrada, esperado):
    assert interpretar_acorde_solicitacao(entrada) == esperado


@pytest.mark.parametrize(
    "entrada",
    [
        "H7",
        "X",
        "",
        "   ",
        "123",
        None,
        123,
    ],
)
def test_interpretar_acorde_solicitacao_invalido(entrada):
    assert interpretar_acorde_solicitacao(entrada) is None


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        # Notas e equivalências enarmônicas
        ("Db", "C#"),
        ("Bbm", "A#m"),

        # Sufixos conhecidos
        ("C7M", "Cmaj7"),
        ("CM7", "Cmaj7"),
        ("Cm7M", "Cm(maj7)"),
        ("Bm7b5", "Bm7(b5)"),
        ("Cø", "Cm7(b5)"),
        ("C°", "Cdim"),
        ("C+", "Caug"),
        ("C2", "Csus2"),
        ("C4", "Csus4"),

        # Sufixos desconhecidos preservados
        ("Cxyz", "Cxyz"),
        ("Cabc", "Cabc"),
        ("C7xyz", "C7xyz"),

        # Inversões
        ("D/F#", "D"),
        ("Am/C", "Am"),

        # Espaços e caracteres invisíveis
        (" C7M ", "Cmaj7"),
        ("C\u200bmaj7", "Cmaj7"),
    ],
)
def test_normalizar_cifra_solicitacao(entrada, esperado):
    assert normalizar_cifra_solicitacao(entrada) == esperado

@pytest.mark.parametrize(
    "entrada",
    [
        "H7",
        "X",
        "",
        "   ",
        "123",
        None,
        123,
    ],
)
def test_normalizar_cifra_solicitacao_invalida(entrada):
    assert normalizar_cifra_solicitacao(entrada) is None