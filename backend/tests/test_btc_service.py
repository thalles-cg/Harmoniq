import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from src.service import btc_service


def preparar_arquivos(monkeypatch, tmp_path):
    btc_dir = tmp_path / "btc"
    btc_dir.mkdir()

    python = btc_dir / "python.exe"
    python.touch()

    script = btc_dir / "transcrever_audio.py"
    script.touch()

    monkeypatch.setattr(btc_service, "BTC_DIR", btc_dir)
    monkeypatch.setattr(btc_service, "BTC_PYTHON", python)
    monkeypatch.setattr(btc_service, "BTC_SCRIPT", script)

    return btc_dir, python, script


def criar_audio(tmp_path):
    audio = tmp_path / "audio.wav"
    audio.write_bytes(b"audio-teste")
    return audio


def test_rejeita_audio_inexistente(monkeypatch, tmp_path):
    preparar_arquivos(monkeypatch, tmp_path)

    audio = tmp_path / "inexistente.wav"

    with pytest.raises(FileNotFoundError, match="Áudio não encontrado"):
        btc_service.transcrever_audio(audio)


def test_rejeita_python_btc_inexistente(monkeypatch, tmp_path):
    btc_dir, python, _ = preparar_arquivos(monkeypatch, tmp_path)
    python.unlink()

    audio = criar_audio(tmp_path)

    with pytest.raises(FileNotFoundError, match="Python do ambiente BTC"):
        btc_service.transcrever_audio(audio)


def test_rejeita_script_btc_inexistente(monkeypatch, tmp_path):
    _, _, script = preparar_arquivos(monkeypatch, tmp_path)
    script.unlink()

    audio = criar_audio(tmp_path)

    with pytest.raises(FileNotFoundError, match="Script de transcrição"):
        btc_service.transcrever_audio(audio)


def test_executa_btc_e_le_json_com_sucesso(monkeypatch, tmp_path):
    btc_dir, python, script = preparar_arquivos(monkeypatch, tmp_path)
    audio = criar_audio(tmp_path)

    dados_esperados = [
        {"inicio": 0.0, "fim": 1.5, "acorde": "Am"},
        {"inicio": 1.5, "fim": 3.0, "acorde": "F"},
    ]

    argumentos = {}

    def executar_simulado(comando, **kwargs):
        argumentos["comando"] = comando
        argumentos["kwargs"] = kwargs

        caminho_json = Path(comando[comando.index("--output-json") + 1])
        caminho_json.write_text(
            json.dumps(dados_esperados),
            encoding="utf-8",
        )

        return SimpleNamespace(
            returncode=0,
            stdout="Transcrição concluída",
            stderr="",
        )

    monkeypatch.setattr(btc_service.subprocess, "run", executar_simulado)

    resultado = btc_service.transcrever_audio(audio)

    assert resultado == dados_esperados

    comando = argumentos["comando"]
    kwargs = argumentos["kwargs"]

    assert comando[0] == str(python)
    assert comando[1] == str(script)
    assert comando[2:4] == ["--audio", str(audio.resolve())]
    assert comando[4] == "--output-json"

    assert kwargs["cwd"] == btc_dir
    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True
    assert kwargs["encoding"] == "utf-8"
    assert kwargs["errors"] == "replace"
    assert kwargs["timeout"] == 600


def test_trata_falha_na_execucao_do_btc(monkeypatch, tmp_path):
    preparar_arquivos(monkeypatch, tmp_path)
    audio = criar_audio(tmp_path)

    def executar_simulado(comando, **kwargs):
        return SimpleNamespace(
            returncode=1,
            stdout="Erro durante a execução",
            stderr="Falha no processamento",
        )

    monkeypatch.setattr(btc_service.subprocess, "run", executar_simulado)

    with pytest.raises(RuntimeError) as erro:
        btc_service.transcrever_audio(audio)

    assert "Falha ao transcrever" in str(erro.value)
    assert "Erro durante a execução" in str(erro.value)
    assert "Falha no processamento" in str(erro.value)


def test_trata_ausencia_do_json_de_resultado(monkeypatch, tmp_path):
    preparar_arquivos(monkeypatch, tmp_path)
    audio = criar_audio(tmp_path)

    def executar_simulado(comando, **kwargs):
        return SimpleNamespace(
            returncode=0,
            stdout="Processo concluído",
            stderr="",
        )

    monkeypatch.setattr(btc_service.subprocess, "run", executar_simulado)

    with pytest.raises(
        RuntimeError,
        match="sem gerar o JSON esperado",
    ):
        btc_service.transcrever_audio(audio)


def test_propaga_timeout_da_execucao(monkeypatch, tmp_path):
    preparar_arquivos(monkeypatch, tmp_path)
    audio = criar_audio(tmp_path)

    def executar_simulado(comando, **kwargs):
        assert kwargs["timeout"] == 600
        raise subprocess.TimeoutExpired(
            cmd=comando,
            timeout=600,
        )

    monkeypatch.setattr(btc_service.subprocess, "run", executar_simulado)

    with pytest.raises(subprocess.TimeoutExpired):
        btc_service.transcrever_audio(audio)