from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.controller.musica import (
    buscar_sequencia,
    normalizar_grau,
)


class FakeQuery:
    def __init__(self, resultados):
        self.resultados = resultados

    def filter(self, condicao):
        return self

    def all(self):
        return self.resultados


class FakeSession:
    def __init__(self, musicas):
        self.musicas = musicas

    def query(self, modelo):
        return FakeQuery(self.musicas)


def criar_musica(titulo, progressao):
    return SimpleNamespace(
        titulo=titulo,
        progressao_relativa=progressao,
    )


def criar_sessao(*musicas):
    return FakeSession(list(musicas))


# ---------------------------------------------------------
# Validação da sequência de busca
# ---------------------------------------------------------


def test_busca_com_sequencia_vazia_retorna_erro():
    db = criar_sessao()

    with pytest.raises(HTTPException) as erro:
        buscar_sequencia(db, [])

    assert erro.value.status_code == 400
    assert erro.value.detail == "Informe pelo menos um grau para pesquisar."


def test_busca_com_sequencia_apenas_com_espacos_retorna_erro():
    db = criar_sessao()

    with pytest.raises(HTTPException) as erro:
        buscar_sequencia(db, [" ", "  ", ""])

    assert erro.value.status_code == 400


def test_busca_remove_espacos_dos_graus():
    musica = criar_musica("Música teste", "I V vi IV")
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        [" I ", " V ", " vi ", " IV "],
    )

    assert len(resultado) == 1
    assert resultado[0]["similaridade"] == 100.0


# ---------------------------------------------------------
# Busca por sequência exata
# ---------------------------------------------------------


def test_encontra_sequencia_exata():
    musica = criar_musica("Música teste", "I V vi IV")
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert len(resultado) == 1
    assert resultado[0]["musica"] is musica
    assert resultado[0]["similaridade"] == 100.0
    assert resultado[0]["ocorrencias"] == 1


def test_encontra_sequencia_no_meio_da_progressao():
    musica = criar_musica(
        "Música teste",
        "ii V I vi IV",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "vi", "IV"],
    )

    assert len(resultado) == 1
    assert resultado[0]["similaridade"] == 100.0


def test_nao_exige_que_a_sequencia_seja_inicio_da_musica():
    musica = criar_musica(
        "Música teste",
        "I IV V vi",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["IV", "V"],
    )

    assert len(resultado) == 1
    assert resultado[0]["similaridade"] == 100.0


def test_nao_retorna_musica_sem_correspondencia():
    musica = criar_musica("Música teste", "I IV V")
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["ii", "iii", "vi"],
    )

    assert resultado == []


# ---------------------------------------------------------
# Similaridade por distância de Levenshtein
# ---------------------------------------------------------


def test_calcula_similaridade_parcial():
    musica = criar_musica(
        "Música teste",
        "I V ii IV",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert len(resultado) == 1
    assert resultado[0]["similaridade"] == 75.0
    assert resultado[0]["ocorrencias"] == 0


def test_considera_apenas_a_melhor_janela():
    musica = criar_musica(
        "Música teste",
        "ii iii I V vi IV",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert len(resultado) == 1
    assert resultado[0]["similaridade"] == 100.0
    assert resultado[0]["ocorrencias"] == 1


def test_compara_progressao_menor_que_a_busca():
    musica = criar_musica(
        "Música teste",
        "I V",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert len(resultado) == 1
    assert resultado[0]["similaridade"] == 50.0
    assert resultado[0]["ocorrencias"] == 0


# ---------------------------------------------------------
# Normalização das qualidades
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "grau, esperado",
    [
        ("I7", "I"),
        ("Imaj", "I"),
        ("imin", "i"),
        ("V7", "V"),
        ("vi7", "vi"),
        ("bII", "bII"),
        ("#IV", "#IV"),
        ("VII", "VII"),
        ("bVII", "bVII"),
    ],
)
def test_normalizar_grau(grau, esperado):
    assert normalizar_grau(grau) == esperado


def test_ignora_qualidades_por_padrao():
    musica = criar_musica(
        "Música teste",
        "Imaj7 V7 vi7 IV",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert len(resultado) == 1
    assert resultado[0]["similaridade"] == 100.0



def test_considera_qualidades_quando_opcao_desativada():
    musica = criar_musica(
        "Música teste",
        "I7 V7 vi7 IV",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
        ignorar_qualidades=False,
    )

    assert len(resultado) == 1
    assert resultado[0]["similaridade"] == 25.0
    assert resultado[0]["ocorrencias"] == 0


def test_nao_normaliza_qualidades_quando_opcao_desativada():
    musica = criar_musica(
        "Música teste",
        "I7 V7 vi7 IV",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I7", "V7", "vi7", "IV"],
        ignorar_qualidades=False,
    )

    assert len(resultado) == 1
    assert resultado[0]["similaridade"] == 100.0


# ---------------------------------------------------------
# Contagem de ocorrências
# ---------------------------------------------------------


def test_conta_todas_as_ocorrencias_exatas():
    musica = criar_musica(
        "Música teste",
        "I V I V I",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "V", "I"],
    )

    assert len(resultado) == 1
    assert resultado[0]["ocorrencias"] == 2
    assert resultado[0]["similaridade"] == 100.0


def test_nao_conta_ocorrencias_parciais():
    musica = criar_musica(
        "Música teste",
        "I V ii IV",
    )
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert len(resultado) == 1
    assert resultado[0]["ocorrencias"] == 0


# ---------------------------------------------------------
# Ordenação dos resultados
# ---------------------------------------------------------


def test_ordena_por_maior_similaridade():
    musica_parcial = criar_musica(
        "Música parcial",
        "I V ii IV",
    )
    musica_exata = criar_musica(
        "Música exata",
        "I V vi IV",
    )

    db = criar_sessao(
        musica_parcial,
        musica_exata,
    )

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert resultado[0]["musica"] is musica_exata
    assert resultado[1]["musica"] is musica_parcial


def test_desempata_por_quantidade_de_ocorrencias():
    musica_uma_ocorrencia = criar_musica(
        "Uma ocorrência",
        "I V vi IV",
    )
    musica_duas_ocorrencias = criar_musica(
        "Duas ocorrências",
        "I V vi IV I V vi IV",
    )

    db = criar_sessao(
        musica_uma_ocorrencia,
        musica_duas_ocorrencias,
    )

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert resultado[0]["musica"] is musica_duas_ocorrencias
    assert resultado[0]["ocorrencias"] == 2


# ---------------------------------------------------------
# Registros sem progressão relativa
# ---------------------------------------------------------


def test_ignora_musicas_sem_progressao_relativa():
    musica_sem_progressao = criar_musica(
        "Sem progressão",
        None,
    )
    musica_com_progressao = criar_musica(
        "Com progressão",
        "I V vi IV",
    )

    db = criar_sessao(
        musica_sem_progressao,
        musica_com_progressao,
    )

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert len(resultado) == 1
    assert resultado[0]["musica"] is musica_com_progressao


def test_ignora_progressao_vazia():
    musica = criar_musica("Música vazia", "")
    db = criar_sessao(musica)

    resultado = buscar_sequencia(
        db,
        ["I", "V"],
    )

    assert resultado == []


# ---------------------------------------------------------
# Limite de resultados
# ---------------------------------------------------------


def test_retorna_no_maximo_cem_resultados():
    musicas = [
        criar_musica(
            f"Música {i}",
            "I V vi IV",
        )
        for i in range(105)
    ]

    db = criar_sessao(*musicas)

    resultado = buscar_sequencia(
        db,
        ["I", "V", "vi", "IV"],
    )

    assert len(resultado) == 100