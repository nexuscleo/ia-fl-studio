import os
import pytest
from bridge.audio.analisador import analisar_audio

def test_analisador_sine_wav():
    wav_path = "tests/fixtures/test_sine_440.wav"
    assert os.path.isfile(wav_path)

    res = analisar_audio(wav_path)
    assert res["ok"] is True
    assert res["taxa_hz"] == 44100
    assert res["duracao_s"] > 1.0
    assert res["correlacao_estereo"] == 1.0
    assert -20.0 < res["lufs_integrado"] < 0.0
    assert -10.0 < res["true_peak_db"] < 0.0
    assert "bandas" in res
    assert "sub" in res["bandas"]
    assert "agudo" in res["bandas"]

def test_analisador_arquivo_inexistente():
    res = analisar_audio("caminho_inexistente.wav")
    assert res["ok"] is False
    assert "não encontrado" in res["erro"].lower()
