import json
import re
from pathlib import Path
from collections import Counter

from src.database import SessionLocal
from src.model import Musica, MusicaAcorde, Acorde, Nota
from src.service.progressao_graus import GRAUS_MAIOR, GRAUS_MENOR

# Equivalências enarmônicas: bemóis para sustenidos.
EQUIVALENCIAS_NOTAS = {
    "Db": "C#",
    "Eb": "D#",
    "Gb": "F#",
    "Ab": "G#",
    "Bb": "A#",
}

# Intervalos em semitons, conforme src/database/seed.py.
QUALIDADES = {
    "maj": {0, 4, 7},
    "min": {0, 3, 7},
    "dim": {0, 3, 6},
    "aug": {0, 4, 8},
    "min6": {0, 3, 7, 9},
    "maj6": {0, 4, 7, 9},
    "min7": {0, 3, 7, 10},
    "minmaj7": {0, 3, 7, 11},
    "maj7": {0, 4, 7, 11},
    "7": {0, 4, 7, 10},
    "dim7": {0, 3, 6, 9},
    "hdim7": {0, 3, 6, 10},
    "sus2": {0, 2, 7},
    "sus4": {0, 5, 7},
    "power": {0, 7},
    "9": {0, 4, 7, 10, 14},
    "min9": {0, 3, 7, 10, 14},
}

SUFIXOS = {
    "maj": "",
    "min": "m",
    "dim": "dim",
    "aug": "aug",
    "min6": "m6",
    "maj6": "6",
    "min7": "m7",
    "minmaj7": "m(maj7)",
    "maj7": "maj7",
    "7": "7",
    "dim7": "dim7",
    "hdim7": "m7(b5)",
    "sus2": "sus2",
    "sus4": "sus4",
    "power": "5",
    "9": "9",
    "min9": "m9",
}

NOTAS_PITCH = {
    "C": 0,
    "C#": 1,
    "D": 2,
    "D#": 3,
    "E": 4,
    "F": 5,
    "F#": 6,
    "G": 7,
    "G#": 8,
    "A": 9,
    "A#": 10,
    "B": 11,
}

# Intervalos da notação Harte para semitons.
INTERVALOS_HARTE = {
    "1": 0,
    "b2": 1,
    "2": 2,
    "#2": 3,
    "b3": 3,
    "3": 4,
    "4": 5,
    "#4": 6,
    "b5": 6,
    "5": 7,
    "#5": 8,
    "b6": 8,
    "6": 9,
    "bb7": 9,
    "b7": 10,
    "7": 11,
   "b9": 13,
    "9": 14,
    "#9": 15,
    "11": 17,
    "#11": 18,
    "b13": 20,
    "13": 21,
}


def normalizar_nota(nota: str) -> str | None:
    """Converte a fundamental para a nomenclatura utilizada pelo banco."""
    nota = EQUIVALENCIAS_NOTAS.get(nota, nota)

    if nota not in NOTAS_PITCH:
        return None

    return nota


def identificar_qualidade(intervalos: set[int]) -> str | None:
    """Identifica uma qualidade somente quando os intervalos são exatos."""
    for qualidade, intervalos_cadastrados in QUALIDADES.items():
        if intervalos == intervalos_cadastrados:
            return qualidade

    return None



def converter_acorde_harte(valor: str) -> str | None:
    """
    Converte uma cifra Harte para uma cifra cadastrada no HarmoniQ.
    Retorna None quando o acorde não é suportado.
    """
    if not valor or not isinstance(valor, str):
        return None

    valor = valor.strip()

    # Inversões não são representadas pelo modelo atual.
    if "/" in valor:
        return None

    correspondencia = re.fullmatch(
        r"([A-G](?:#|b)?):(.+)",
        valor
    )

    if not correspondencia:
        return None

    fundamental_original, qualidade_harte = correspondencia.groups()
    fundamental = normalizar_nota(fundamental_original)

    if fundamental is None:
        return None

    # Qualidades-base na notação Harte.
    bases = {
        "maj": {0, 4, 7},
        "min": {0, 3, 7},
        "dim": {0, 3, 6},
        "aug": {0, 4, 8},
        "maj7": {0, 4, 7, 11},
        "min7": {0, 3, 7, 10},
        "7": {0, 4, 7, 10},
        "dim7": {0, 3, 6, 9},
        "sus2": {0, 2, 7},
        "sus4": {0, 5, 7},
        "5": {0, 7},
        "9": {0, 4, 7, 10, 14},
        "min9": {0, 3, 7, 10, 14},
    }

    # Tenta identificar uma qualidade-base com intervalos adicionais.
    match_base = re.fullmatch(
        r"([a-zA-Z0-9]*)(?:\(([^()]*)\))?",
        qualidade_harte
    )

    if not match_base:
        return None

    base, adicionais = match_base.groups()

    if base in bases:
        intervalos = set(bases[base])

    elif base == "":
        intervalos = {0}

    else:
        return None

    if adicionais:
        componentes = [
            item.strip()
            for item in adicionais.split(",")
        ]

        if any(
            componente not in INTERVALOS_HARTE
            for componente in componentes
        ):
            return None

        intervalos.update(
            INTERVALOS_HARTE[componente]
            for componente in componentes
        )

    qualidade = identificar_qualidade(intervalos)

    if qualidade is None:
        return None

    return fundamental + SUFIXOS[qualidade]

def normalizar_tom(valor: str) -> str | None:
    """
    Normaliza o tom identificado pelo ChoCo para o formato do HarmoniQ.
    Exemplos: Bb -> A#, A:min -> Am, C:maj -> C.
    """
    if not valor or not isinstance(valor, str):
        return None

    valor = valor.strip()

    if ":" in valor:
        nota, modo = valor.split(":", 1)

        if modo == "min":
            sufixo = "m"
        elif modo == "maj":
            sufixo = ""
        else:
            return None
    else:
        nota = valor
        sufixo = ""

    nota = normalizar_nota(nota)

    if nota is None:
        return None

    return nota + sufixo


def gerar_progressao_otimizada(
    acordes: list[str],
    tom: str,
    acordes_db: dict,
    notas_db: dict,
    notas_por_id: dict
) -> str:
    """
    Gera a progressão relativa utilizando dados já carregados do banco.
    Evita consultas SQL para cada acorde.
    """
    eh_menor = tom.endswith("m")
    tonica = tom[:-1] if eh_menor else tom

    nota_tom = notas_db.get(tonica)

    if not nota_tom:
        return " ".join(acordes)

    tabela = GRAUS_MENOR if eh_menor else GRAUS_MAIOR
    graus = []

    for nome_cifra in acordes:
        acorde = acordes_db[nome_cifra]

        nota_acorde = notas_por_id.get(acorde.nota_fundamental_id)

        if not nota_acorde:
            graus.append(nome_cifra)
            continue

        intervalo = (
            nota_acorde.pitch_class - nota_tom.pitch_class
        ) % 12

        grau = tabela.get(intervalo, nome_cifra)

        if "maj7" in nome_cifra:
            if "7" not in grau:
                grau += "maj7"
        elif "7" in nome_cifra and "7" not in grau:
            grau += "7"

        graus.append(grau)

    return " ".join(graus)

if __name__ == "__main__":
    diretorio = (
        Path(__file__).resolve().parents[3]
        / "choco"
        / "smashub-choco-f7dd3ee"
        / "partitions"
        / "biab-internet-corpus"
        / "choco"
        / "jams"
    )

    arquivos = sorted(diretorio.glob("*.jams"))

    db = SessionLocal()

    estatisticas = Counter()

    try:
        # Carrega os acordes e notas cadastrados no HarmoniQ.
        acordes_db = {
            acorde.nome_cifra: acorde
            for acorde in db.query(Acorde).all()
        }

        notas_lista = db.query(Nota).all()

        notas_db = {
            nota.nome: nota
            for nota in notas_lista
        }

        notas_por_id = {
            nota.id: nota
            for nota in notas_lista
        }

        # Evita importar títulos já existentes.
        titulos_existentes = {
            titulo
            for (titulo,) in db.query(Musica.titulo).all()
        }

        for arquivo in arquivos:
            try:
                with arquivo.open("r", encoding="utf-8") as f:
                    dados = json.load(f)

                metadados = dados["file_metadata"]
                anotacoes = dados["annotations"]

                titulo = metadados.get("title", "").strip()

                if not titulo:
                    estatisticas["Sem título"] += 1
                    continue

                if titulo in titulos_existentes:
                    estatisticas["Já existentes"] += 1
                    continue

                anotacao_tom = next(
                    (
                        a for a in anotacoes
                        if a["namespace"] == "key_mode"
                    ),
                    None
                )

                anotacao_acordes = next(
                    (
                        a for a in anotacoes
                        if a["namespace"] == "chord_harte"
                    ),
                    None
                )

                if not anotacao_tom or not anotacao_acordes:
                    estatisticas["Anotações ausentes"] += 1
                    continue

                valores_tom = {
                    evento["value"]
                    for evento in anotacao_tom["data"]
                }

                if len(valores_tom) != 1:
                    estatisticas["Tom ausente ou múltiplo"] += 1
                    continue

                tom_original = next(iter(valores_tom))
                tom = normalizar_tom(tom_original)

                if not tom or tom not in notas_db and tom[:-1] not in notas_db:
                    estatisticas["Tom inválido"] += 1
                    continue

                eventos = anotacao_acordes["data"]

                if not eventos:
                    estatisticas["Sem acordes"] += 1
                    continue

                cifras = []

                for evento in eventos:
                    cifra = converter_acorde_harte(
                        evento["value"]
                    )

                    if cifra is None or cifra not in acordes_db:
                        cifras = []
                        break

                    cifras.append(cifra)

                if not cifras:
                    estatisticas["Acordes não suportados"] += 1
                    continue

                progressao = gerar_progressao_otimizada(
                    cifras,
                    tom,
                    acordes_db,
                    notas_db,
                    notas_por_id
                )

                musica = Musica(
                    titulo=titulo,
                    tom=tom,
                    progressao_relativa=progressao
                )

                db.add(musica)
                db.flush()

                associacoes = [
                    MusicaAcorde(
                        musica_id=musica.id,
                        posicao=posicao,
                        acorde_id=acordes_db[cifra].id
                    )
                    for posicao, cifra in enumerate(cifras)
                ]

                db.add_all(associacoes)
                db.commit()

                titulos_existentes.add(titulo)
                estatisticas["Importadas"] += 1

            except Exception as erro:
                db.rollback()

                print(
                    f"Erro ao importar {arquivo.name}: {erro}"
                )

                estatisticas["Falhas"] += 1

        print("\nRESULTADO DA IMPORTAÇÃO")
        print("-" * 45)

        for motivo, quantidade in estatisticas.most_common():
            print(f"{motivo:30} -> {quantidade}")

        print(f"\nTotal de arquivos: {len(arquivos)}")

    finally:
        db.close()