import pytest
from src.service.normalizacao_acorde import normalizar_acorde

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