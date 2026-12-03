from pathlib import Path

MIN_DURATION = 0.3

def load_lab(lab_path: str | Path) -> list[dict]:
  """
  Lê um arquivo .lab do BTC e retorna seus eventos.
  Cada evento contém início, fim, duração e acorde.
  """
  events = []

  with open(lab_path, "r", encoding="utf-8") as file:
    for line in file:
      parts = line.split()

      if len(parts) != 3:
        continue

      start, end = float(parts[0]), float(parts[1])
      chord = parts[2]

      events.append({
        "start": start,
        "end": end,
        "duration": end - start,
        "chord": chord,
      })

  return events

def get_chord_root(chord: str) -> str:
  """Retorna a nota fundamental do acorde."""
  return chord.split(":", maxsplit=1)[0]


def clean_chord_events(events: list[dict], min_duration: float = MIN_DURATION) -> list[dict]:
  cleaned = []

  for event in events:
    chord = event["chord"]
    start = event["start"]
    end = event["end"]

    # Ignora eventos sem acorde identificado.
    if chord == "N":
      continue

    current = {
      "start": start,
      "end": end,
      "duration": end - start,
      "chord": chord,
    }

    # Agrupa somente rótulos idênticos e temporalmente consecutivos.
    if (
      cleaned
      and cleaned[-1]["chord"] == chord
      and abs(cleaned[-1]["end"] - start) < 0.001
    ):
      cleaned[-1]["end"] = end
      cleaned[-1]["duration"] = end - cleaned[-1]["start"]
    else:
      cleaned.append(current)

  # Remove eventos curtos depois de agrupar os rótulos idênticos.
  cleaned = [
    event
    for event in cleaned
    if event["duration"] >= min_duration
  ]

  return cleaned


def process_lab(lab_path: str | Path, min_duration: float = MIN_DURATION) -> list[dict]:
  """Lê e limpa um arquivo .lab do BTC."""
  events = load_lab(lab_path)
  return clean_chord_events(events, min_duration)


def print_chord_events(events: list[dict]) -> None:
  """Exibe a sequência limpa em formato legível."""
  for event in events:
    print(
      f'{event["start"]:6.3f}s - {event["end"]:6.3f}s | '
      f'{event["chord"]:<8} | {event["duration"]:.3f}s'
    )


if __name__ == "__main__":
  import argparse

  parser = argparse.ArgumentParser(
      description="Limpa eventos de acordes gerados pelo BTC."
  )
  parser.add_argument("lab_path", help="Caminho para o arquivo .lab")
  parser.add_argument(
      "--min-duration",
      type=float,
      default=MIN_DURATION,
      help="Duração mínima do evento em segundos (padrão: 0.3)",
  )

  args = parser.parse_args()

  result = process_lab(args.lab_path, args.min_duration)
  print_chord_events(result)