import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from postprocess import process_lab

BTC_DIR = Path(__file__).resolve().parent
TEST_SCRIPT = BTC_DIR / "test.py"

def transcrever_audio(caminho_audio: str | Path, caminho_json: str | Path) -> None:
  audio = Path(caminho_audio).resolve()
  arquivo_saida = Path(caminho_json).resolve()

  if not audio.is_file():
    raise FileNotFoundError(f"Áudio não encontrado: {audio}")

  if not TEST_SCRIPT.is_file():
    raise FileNotFoundError(f"Script BTC não encontrado: {TEST_SCRIPT}")

  arquivo_saida.parent.mkdir(parents=True, exist_ok=True)

  # Cria diretórios temporários para isolar o áudio e a transcrição.
  with tempfile.TemporaryDirectory(prefix="harmoniq_btc_") as temp:
    temp_dir = Path(temp)
    pasta_audio = temp_dir / "audio"
    pasta_saida = temp_dir / "saida"

    pasta_audio.mkdir()
    pasta_saida.mkdir()

    # Mantém o nome e a extensão original do áudio.
    audio_temporario = pasta_audio / audio.name

    import shutil
    shutil.copy2(audio, audio_temporario)

    # Executa o BTC usando o Python do ambiente virtual atual.
    resultado = subprocess.run(
      [
        sys.executable,
        str(TEST_SCRIPT),
        "--audio_dir",
        str(pasta_audio),
        "--save_dir",
        str(pasta_saida),
        "--voca",
        "True",
      ],
      cwd=BTC_DIR,
      capture_output=True,
      text=True,
      encoding="utf-8",
      errors="replace",
    )

    if resultado.returncode != 0:
      raise RuntimeError(
        "A execução do BTC falhou.\n"
        f"Saída:\n{resultado.stdout}\n"
        f"Erros:\n{resultado.stderr}"
      )

    arquivo_lab = pasta_saida / f"{audio.stem}.lab"

    if not arquivo_lab.is_file():
      raise RuntimeError(
        "O BTC terminou sem gerar o arquivo de transcrição esperado."
      )

    # Reutiliza a limpeza já implementada no projeto.
    eventos = process_lab(arquivo_lab)

    resposta = [
      {
        "inicio": round(evento["start"], 3),
        "fim": round(evento["end"], 3),
        "acorde": evento["chord"],
      }
      for evento in eventos
    ]

    arquivo_saida.write_text(
      json.dumps(resposta, ensure_ascii=False, indent=2),
      encoding="utf-8",
    )

if __name__ == "__main__":
  parser = argparse.ArgumentParser(
    description="Transcreve um áudio para uma sequência de acordes."
  )
  parser.add_argument("--audio", required=True)
  parser.add_argument("--output-json", required=True)
  args = parser.parse_args()

  transcrever_audio(args.audio, args.output_json)
  print(f"Transcrição salva em: {args.output_json}")