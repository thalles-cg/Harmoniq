from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.model import Musica, MusicaAcorde
from src.controller.musica import buscar_repertorio
from src.service.musica import buscar_por_repertorio


class FakeQuery:
    def __init__(self, resultados):
        self.resultados = resultados

    def filter(self, condicao):
        musica_id = condicao.right.value
        self.resultados = self.resultados.get(musica_id, [])
        return self

    def order_by(self, *args):
        return self

    def all(self):
        return self.resultados


class FakeSession:
    def __init__(self, musicas, acordes_por_musica=None):
        self.musicas = musicas
        self.acordes_por_musica = acordes_por_musica or {}

    def query(self, modelo):
        if modelo is Musica:
            return FakeQuery(self.musicas)

        if modelo is MusicaAcorde:
            return FakeQuery(self.acordes_por_musica)

        raise ValueError(f"Modelo não esperado: {modelo}")


def criar_musica(titulo, musica_id):
    return SimpleNamespace(
        id=musica_id,
        titulo=titulo,
    )


def criar_musica_acorde(nome_cifra):
    acorde = (
        SimpleNamespace(nome_cifra=nome_cifra)
        if nome_cifra is not None
        else None
    )

    return SimpleNamespace(acorde=acorde)


def criar_sessao(*musicas, acordes_por_musica=None):
    return FakeSession(
        list(musicas),
        acordes_por_musica,
    )


# ---------------------------------------------------------
# Validação da entrada
# ---------------------------------------------------------


def test_busca_por_repertorio_vazio_retorna_lista_vazia():
    db = criar_sessao()

    resultado = buscar_por_repertorio(db, [])

    assert resultado == []


def test_busca_por_repertorio_apenas_com_espacos_retorna_lista_vazia():
    db = criar_sessao()

    resultado = buscar_por_repertorio(
        db,
        [" ", "  ", ""],
    )

    assert resultado == []


def test_controller_rejeita_repertorio_vazio():
    db = criar_sessao()

    with pytest.raises(HTTPException) as erro:
        buscar_repertorio(db, [])

    assert erro.value.status_code == 400
    assert erro.value.detail == "Informe pelo menos um acorde."


def test_controller_rejeita_repertorio_apenas_com_espacos():
    db = criar_sessao()

    with pytest.raises(HTTPException) as erro:
        buscar_repertorio(db, [" ", "  "])

    assert erro.value.status_code == 400


# ---------------------------------------------------------
# Cálculo de compatibilidade
# ---------------------------------------------------------


def test_encontra_musica_com_todos_os_acordes_conhecidos():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
                criar_musica_acorde("F"),
            ]
        },
    )

    resultado = buscar_por_repertorio(
        db,
        ["C", "G", "Am", "F"],
    )

    assert len(resultado) == 1
    assert resultado[0]["musica"] is musica
    assert resultado[0]["porcentagem"] == 100.0
    assert resultado[0]["acordes_conhecidos"] == ["Am", "C", "F", "G"]
    assert resultado[0]["acordes_faltantes"] == []


def test_calcula_porcentagem_de_acordes_conhecidos():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
                criar_musica_acorde("F"),
            ]
        },
    )

    resultado = buscar_por_repertorio(
        db,
        ["C", "G"],
    )

    assert len(resultado) == 1
    assert resultado[0]["porcentagem"] == 50.0
    assert resultado[0]["acordes_conhecidos"] == ["C", "G"]
    assert resultado[0]["acordes_faltantes"] == ["Am", "F"]


def test_porcentagem_considera_frequencia_dos_acordes():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
                criar_musica_acorde("C"),
                criar_musica_acorde("Am"),
            ]
        },
    )

    resultado = buscar_por_repertorio(db, ["C"])

    assert len(resultado) == 1
    assert resultado[0]["porcentagem"] == 50.0


def test_acordes_conhecidos_nao_sao_repetidos():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
            ]
        },
    )

    resultado = buscar_por_repertorio(db, ["C"])

    assert resultado[0]["acordes_conhecidos"] == ["C"]
    assert resultado[0]["acordes_faltantes"] == ["G"]


def test_acordes_faltantes_sao_ordenados():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
                criar_musica_acorde("F"),
                criar_musica_acorde("C"),
            ]
        },
    )

    resultado = buscar_por_repertorio(db, ["C"])

    assert resultado[0]["acordes_faltantes"] == ["Am", "F", "G"]


def test_arredonda_porcentagem_para_uma_casa_decimal():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
            ]
        },
    )

    resultado = buscar_por_repertorio(db, ["C"])

    assert resultado[0]["porcentagem"] == 33.3


# ---------------------------------------------------------
# Normalização da entrada
# ---------------------------------------------------------


def test_remove_espacos_dos_acordes_informados():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
            ]
        },
    )

    resultado = buscar_por_repertorio(
        db,
        [" C ", " G "],
    )

    assert len(resultado) == 1
    assert resultado[0]["porcentagem"] == 100.0


def test_acordes_repetidos_na_entrada_nao_alteram_porcentagem():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
            ]
        },
    )

    resultado = buscar_por_repertorio(
        db,
        ["C", "C", "C", "G"],
    )

    assert resultado[0]["porcentagem"] == 100.0


def test_comparacao_de_acordes_e_exata():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("Cm"),
            ]
        },
    )

    resultado = buscar_por_repertorio(db, ["C"])

    assert resultado[0]["porcentagem"] == 50.0
    assert resultado[0]["acordes_conhecidos"] == ["C"]
    assert resultado[0]["acordes_faltantes"] == ["Cm"]


# ---------------------------------------------------------
# Músicas sem acordes válidos
# ---------------------------------------------------------


def test_ignora_musica_sem_acordes():
    musica = criar_musica("Sem acordes", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={1: []},
    )

    resultado = buscar_por_repertorio(db, ["C"])

    assert resultado == []


def test_ignora_acordes_sem_relacionamento_com_acorde():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde(None),
            ]
        },
    )

    resultado = buscar_por_repertorio(db, ["C"])

    assert resultado == []


def test_ignora_musica_sem_acordes_conhecidos():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
            ]
        },
    )

    resultado = buscar_por_repertorio(db, ["C", "F"])

    assert resultado == []


# ---------------------------------------------------------
# Limiar mínimo de compatibilidade
# ---------------------------------------------------------


def test_aplica_limiar_minimo():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
                criar_musica_acorde("F"),
            ]
        },
    )

    resultado = buscar_por_repertorio(
        db,
        ["C", "G"],
        limiar_minimo=50.0,
    )

    assert len(resultado) == 1
    assert resultado[0]["porcentagem"] == 50.0


def test_exclui_musica_abaixo_do_limiar_minimo():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
                criar_musica_acorde("F"),
            ]
        },
    )

    resultado = buscar_por_repertorio(
        db,
        ["C"],
        limiar_minimo=50.1,
    )

    assert resultado == []


def test_limiar_minimo_padrao_permite_qualquer_compatibilidade_positiva():
    musica = criar_musica("Música teste", 1)

    db = criar_sessao(
        musica,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
                criar_musica_acorde("F"),
            ]
        },
    )

    resultado = buscar_por_repertorio(db, ["C"])

    assert len(resultado) == 1
    assert resultado[0]["porcentagem"] == 25.0


# ---------------------------------------------------------
# Ordenação dos resultados
# ---------------------------------------------------------


def test_ordena_resultados_por_porcentagem_decrescente():
    musica_parcial = criar_musica("Parcial", 1)
    musica_completa = criar_musica("Completa", 2)
    musica_intermediaria = criar_musica("Intermediária", 3)

    db = criar_sessao(
        musica_parcial,
        musica_completa,
        musica_intermediaria,
        acordes_por_musica={
            1: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
                criar_musica_acorde("F"),
            ],
            2: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
            ],
            3: [
                criar_musica_acorde("C"),
                criar_musica_acorde("G"),
                criar_musica_acorde("Am"),
            ],
        },
    )

    resultado = buscar_por_repertorio(
        db,
        ["C", "G"],
    )

    assert [item["musica"] for item in resultado] == [
        musica_completa,
        musica_intermediaria,
        musica_parcial,
    ]

    assert [item["porcentagem"] for item in resultado] == [
        100.0,
        66.7,
        50.0,
    ]


# ---------------------------------------------------------
# Limite de resultados
# ---------------------------------------------------------


def test_retorna_no_maximo_cem_resultados():
    musicas = [
        criar_musica(f"Música {i}", i)
        for i in range(105)
    ]

    acordes_por_musica = {
        i: [
            criar_musica_acorde("C"),
        ]
        for i in range(105)
    }

    db = criar_sessao(
        *musicas,
        acordes_por_musica=acordes_por_musica,
    )

    resultado = buscar_por_repertorio(db, ["C"])

    assert len(resultado) == 100