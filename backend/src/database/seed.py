from sqlalchemy.orm import Session
from src.database import SessionLocal
from src.model import (
  Acorde,
  AcordeNota,
  Musica,
  MusicaAcorde,
  Nota,
  QualidadeAcorde,
)

QUALIDADES = {
  "min": {
    "sufixo": "m",
    "nome": "Menor",
    "descricao": "Tríade menor",
    "intervalos": [0, 3, 7],
  },
  "maj": {
    "sufixo": "",
    "nome": "Maior",
    "descricao": "Tríade maior",
    "intervalos": [0, 4, 7],
  },
  "dim": {
    "sufixo": "dim",
    "nome": "Diminuto",
    "descricao": "Tríade diminuta",
    "intervalos": [0, 3, 6],
  },
  "aug": {
    "sufixo": "aug",
    "nome": "Aumentado",
    "descricao": "Tríade aumentada",
    "intervalos": [0, 4, 8],
  },
  "min6": {
    "sufixo": "m6",
    "nome": "Menor com Sexta",
    "descricao": "Acorde menor com sexta maior",
    "intervalos": [0, 3, 7, 9],
  },
  "maj6": {
    "sufixo": "6",
    "nome": "Maior com Sexta",
    "descricao": "Acorde maior com sexta maior",
    "intervalos": [0, 4, 7, 9],
  },
  "min7": {
    "sufixo": "m7",
    "nome": "Menor com Sétima",
    "descricao": "Acorde menor com sétima menor",
    "intervalos": [0, 3, 7, 10],
  },
  "minmaj7": {
    "sufixo": "m(maj7)",
    "nome": "Menor com Sétima Maior",
    "descricao": "Acorde menor com sétima maior",
    "intervalos": [0, 3, 7, 11],
  },
  "maj7": {
    "sufixo": "maj7",
    "nome": "Maior com Sétima Maior",
    "descricao": "Acorde maior com sétima maior",
    "intervalos": [0, 4, 7, 11],
  },
  "7": {
    "sufixo": "7",
    "nome": "Dominante",
    "descricao": "Acorde maior com sétima menor",
    "intervalos": [0, 4, 7, 10],
  },
  "dim7": {
    "sufixo": "dim7",
    "nome": "Sétima Diminuta",
    "descricao": "Acorde diminuto com sétima diminuta",
    "intervalos": [0, 3, 6, 9],
  },
  "hdim7": {
    "sufixo": "m7(b5)",
    "nome": "Meio-Diminuto",
    "descricao": "Acorde meio-diminuto",
    "intervalos": [0, 3, 6, 10],
  },
  "sus2": {
    "sufixo": "sus2",
    "nome": "Segunda Suspensa",
    "descricao": "Acorde com terça substituída pela segunda",
    "intervalos": [0, 2, 7],
  },
  "sus4": {
    "sufixo": "sus4",
    "nome": "Quarta Suspensa",
    "descricao": "Acorde com terça substituída pela quarta",
    "intervalos": [0, 5, 7],
  },
  "power": {
    "sufixo": "5",
    "nome": "Power Chord",
    "descricao": "Acorde formado pela fundamental e quinta",
    "intervalos": [0, 7],
  },
  "9": {
    "sufixo": "9",
    "nome": "Nona",
    "descricao": "Acorde dominante com nona",
    "intervalos": [0, 4, 7, 10, 14],
  },
  "min9": {
    "sufixo": "m9",
    "nome": "Menor com Nona",
    "descricao": "Acorde menor com sétima menor e nona",
    "intervalos": [0, 3, 7, 10, 14],
  },
}

NOTAS = [
  {"nome": "C", "pitch_class": 0},
  {"nome": "C#", "pitch_class": 1},
  {"nome": "D", "pitch_class": 2},
  {"nome": "D#", "pitch_class": 3},
  {"nome": "E", "pitch_class": 4},
  {"nome": "F", "pitch_class": 5},
  {"nome": "F#", "pitch_class": 6},
  {"nome": "G", "pitch_class": 7},
  {"nome": "G#", "pitch_class": 8},
  {"nome": "A", "pitch_class": 9},
  {"nome": "A#", "pitch_class": 10},
  {"nome": "B", "pitch_class": 11},
]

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

def seed_notas(db: Session):
  for dados in NOTAS:
    nota = db.query(Nota).filter(
      Nota.nome == dados["nome"]
    ).first()

    if nota is None:
      db.add(Nota(**dados))

  db.commit()


def seed_qualidades(db: Session):
  for codigo, dados in QUALIDADES.items():
    qualidade = db.query(QualidadeAcorde).filter(
      QualidadeAcorde.codigo == codigo
    ).first()

    if qualidade is None:
      qualidade = QualidadeAcorde(
        codigo=codigo,
        **dados,
      )
      db.add(qualidade)
    else:
      qualidade.sufixo = dados["sufixo"]
      qualidade.nome = dados["nome"]
      qualidade.descricao = dados["descricao"]
      qualidade.intervalos = dados["intervalos"]

  db.commit()

def seed_acordes(db: Session):
  notas = {
    nota.nome: nota
    for nota in db.query(Nota).all()
  }

  qualidades = {
    qualidade.codigo: qualidade
    for qualidade in db.query(QualidadeAcorde).all()
  }

  if len(notas) != 12:
    raise ValueError(
      "É necessário cadastrar as 12 notas antes dos acordes."
    )

  try:
    for nome_fundamental, nome_extenso in NOMES_NOTAS.items():
      fundamental = notas[nome_fundamental]

      for codigo, dados in QUALIDADES.items():
        qualidade = qualidades[codigo]

        nome_cifra = (
          nome_fundamental + qualidade.sufixo
        )

        acorde = db.query(Acorde).filter(
          Acorde.nome_cifra == nome_cifra
        ).first()

        if acorde is None:
          acorde = Acorde(
            nome_cifra=nome_cifra,
            nome_extenso=(
              f"{nome_extenso} {qualidade.nome}"
            ),
            nota_fundamental_id=fundamental.id,
            qualidade_id=qualidade.id,
          )
          db.add(acorde)
          db.flush()
        else:
          acorde.nome_extenso = (
            f"{nome_extenso} {qualidade.nome}"
          )
          acorde.nota_fundamental_id = fundamental.id
          acorde.qualidade_id = qualidade.id

        pitch_classes = {
          (
            fundamental.pitch_class + intervalo
          ) % 12
          for intervalo in qualidade.intervalos
        }

        notas_acorde = [
          nota
          for nota in notas.values()
          if nota.pitch_class in pitch_classes
        ]

        relacoes_atuais = {
          relacao.nota_id: relacao
          for relacao in db.query(AcordeNota).filter(
            AcordeNota.acorde_id == acorde.id
          ).all()
        }

        ids_esperados = {
          nota.id for nota in notas_acorde
        }

        for nota_id, relacao in relacoes_atuais.items():
          if nota_id not in ids_esperados:
            db.delete(relacao)

        for nota in notas_acorde:
          if nota.id not in relacoes_atuais:
            db.add(
              AcordeNota(
                acorde_id=acorde.id,
                nota_id=nota.id,
              )
            )

    db.commit()

  except Exception:
    db.rollback()
    raise

def seed():
  db = SessionLocal()

  try:
    seed_notas(db)
    seed_qualidades(db)
    seed_acordes(db)
  finally:
    db.close()

if __name__ == "__main__":
  seed()