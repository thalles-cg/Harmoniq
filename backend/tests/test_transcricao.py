from io import BytesIO
import pytest
from fastapi import HTTPException, UploadFile
from src.controller import transcricao as controller

def criar_upload(nome: str, conteudo: bytes = b"audio-teste") -> UploadFile:
    return UploadFile(
        filename=nome,
        file=BytesIO(conteudo),
    )


def test_rejeita_formato_nao_suportado():
    arquivo = criar_upload("audio.txt")

    with pytest.raises(HTTPException) as erro:
        controller.transcrever(arquivo)

    assert erro.value.status_code == 400
    assert erro.value.detail == "Formato de áudio não suportado."


def test_transcreve_arquivo_wav_e_remove_temporario(monkeypatch):
    arquivo = criar_upload("audio.wav")
    dados_esperados = [{"inicio": 0.0, "fim": 1.0, "acorde": "Am"}]
    caminhos = {}

    def transcrever_simulado(caminho):
        caminhos["arquivo"] = caminho
        assert caminho.exists()
        assert caminho.suffix == ".wav"
        assert caminho.read_bytes() == b"audio-teste"
        return dados_esperados

    monkeypatch.setattr(controller, "transcrever_audio", transcrever_simulado)

    resultado = controller.transcrever(arquivo)

    assert resultado == dados_esperados
    assert not caminhos["arquivo"].exists()
    assert arquivo.file.closed


def test_converte_audio_e_remove_arquivos_temporarios(monkeypatch):
    arquivo = criar_upload("audio.mp3")
    caminhos = {}

    def converter_simulado(caminho_original):
        caminhos["original"] = caminho_original
        caminho_wav = caminho_original.with_suffix(".wav")
        caminho_wav.write_bytes(b"wav-convertido")
        caminhos["wav"] = caminho_wav
        return caminho_wav

    def transcrever_simulado(caminho):
        assert caminho == caminhos["wav"]
        assert caminho.exists()
        assert caminho.read_bytes() == b"wav-convertido"
        return [{"acorde": "C"}]

    monkeypatch.setattr(controller, "converter_para_wav", converter_simulado)
    monkeypatch.setattr(controller, "transcrever_audio", transcrever_simulado)

    resultado = controller.transcrever(arquivo)

    assert resultado == [{"acorde": "C"}]
    assert not caminhos["original"].exists()
    assert not caminhos["wav"].exists()
    assert arquivo.file.closed


def test_falha_na_transcricao_retorna_http_500_e_remove_temporario(monkeypatch):
    arquivo = criar_upload("audio.wav")
    caminhos = {}

    def transcrever_simulado(caminho):
        caminhos["arquivo"] = caminho
        raise RuntimeError("Falha simulada no BTC")

    monkeypatch.setattr(controller, "transcrever_audio", transcrever_simulado)

    with pytest.raises(HTTPException) as erro:
        controller.transcrever(arquivo)

    assert erro.value.status_code == 500
    assert "Falha simulada no BTC" in erro.value.detail
    assert not caminhos["arquivo"].exists()
    assert arquivo.file.closed


def test_remove_wav_parcial_quando_conversao_falha(monkeypatch):
    arquivo = criar_upload("audio.mp3")
    caminhos = {}

    def converter_simulado(caminho_original):
        caminhos["original"] = caminho_original

        caminho_wav = caminho_original.with_suffix(".wav")
        caminho_wav.write_bytes(b"wav-incompleto")
        caminhos["wav"] = caminho_wav

        raise RuntimeError("Falha simulada no FFmpeg")

    monkeypatch.setattr(controller, "converter_para_wav", converter_simulado)

    try:
        with pytest.raises(HTTPException) as erro:
            controller.transcrever(arquivo)

        assert erro.value.status_code == 500
        assert "Falha simulada no FFmpeg" in erro.value.detail
        assert not caminhos["original"].exists()

        # Este teste deve revelar o problema atual:
        # o WAV parcial não é removido quando a conversão falha.
        assert not caminhos["wav"].exists()

        assert arquivo.file.closed
    finally:
        if "wav" in caminhos:
            caminhos["wav"].unlink(missing_ok=True)