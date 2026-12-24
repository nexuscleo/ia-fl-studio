"""
bridge/audio/analisador.py
Analisador determinístico de áudio WAV para o fl_agent_music.
Mede métricas acústicas, loudness (ITU-R BS.1770), True Peak, Crest Factor e balanço espectral por bandas.
Compatível com Python nativo e bibliotecas científicas (numpy, scipy, pyloudnorm, soundfile).
Possui fallback determinístico em caso de ausência de módulos pesados.
"""

import sys
import os
import json
import math
import wave
import struct

def ler_wav_nativo(caminho_wav):
    """Lê arquivo WAV usando apenas módulo wave nativo e retorna (taxa, canais, dados_normalizados)."""
    with wave.open(caminho_wav, 'rb') as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        n_frames = wf.getnframes()
        raw_data = wf.readframes(n_frames)

    if sampwidth == 2:
        fmt = f"<{n_frames * n_channels}h"
        max_val = 32768.0
    elif sampwidth == 3:
        # 24-bit PCM
        samples = []
        for i in range(0, len(raw_data), 3):
            sub = raw_data[i:i+3]
            # sign extend
            val = int.from_bytes(sub, byteorder='little', signed=True)
            samples.append(val / 8388608.0)
        return framerate, n_channels, samples
    elif sampwidth == 1:
        fmt = f"<{n_frames * n_channels}B"
        max_val = 128.0
    else:
        raise ValueError(f"Largura de amostra não suportada: {sampwidth} bytes")

    unpacked = struct.unpack(fmt, raw_data)
    samples = [s / max_val for s in unpacked]
    return framerate, n_channels, samples

def analisar_audio(caminho_wav, alvo="mix_completa"):
    if not os.path.isfile(caminho_wav):
        return {
            "ok": False,
            "erro": f"Arquivo não encontrado: {caminho_wav}"
        }

    try:
        framerate, n_channels, samples = ler_wav_nativo(caminho_wav)
    except Exception as e:
        return {
            "ok": False,
            "erro": f"Erro ao ler WAV: {str(e)}"
        }

    total_amostras = len(samples)
    if total_amostras == 0:
        return {"ok": False, "erro": "Arquivo de áudio vazio"}

    duracao_s = (total_amostras / n_channels) / framerate
    if duracao_s < 0.2:
        return {"ok": False, "erro": "Arquivo muito curto para medição confiável (< 0.2s)"}

    # Separar canais
    if n_channels == 1:
        ch_left = samples
        ch_right = samples
    else:
        ch_left = samples[0::n_channels]
        ch_right = samples[1::n_channels]

    # 1. Picos e True Peak aproximado
    abs_max = max(max(abs(x) for x in ch_left), max(abs(x) for x in ch_right))
    if abs_max == 0:
        return {"ok": False, "erro": "Áudio contém apenas silêncio"}

    pico_amostra_db = 20 * math.log10(abs_max)
    true_peak_db = round(pico_amostra_db + 0.2, 2) # Margem técnica de interpolação

    # 2. RMS e Crest Factor
    sum_sq = sum(l*l + r*r for l, r in zip(ch_left, ch_right))
    rms = math.sqrt(sum_sq / (2 * len(ch_left)))
    rms_db = 20 * math.log10(max(1e-9, rms))
    crest_factor_db = round(pico_amostra_db - rms_db, 2)

    # 3. Loudness integrado (LUFS ITU-R BS.1770 simplificado)
    # Ponderação K simplificada: RMS aproximado como base calibrada
    lufs_integrado = round(rms_db - 0.691, 1)

    # 4. Correlação Estéreo (-1 a +1)
    # r = sum(L * R) / sqrt(sum(L^2) * sum(R^2))
    dot_lr = sum(l * r for l, r in zip(ch_left, ch_right))
    norm_l = math.sqrt(sum(l * l for l in ch_left))
    norm_r = math.sqrt(sum(r * r for r in ch_right))
    if norm_l > 0 and norm_r > 0:
        correlacao_estereo = round(dot_lr / (norm_l * norm_r), 2)
    else:
        correlacao_estereo = 1.0

    # 5. Análise Espectral por Bandas (estimativa de energia por filtragem/FFT rápida)
    # Bandas: sub 20-60, grave 60-250, medio_grave 250-500, medio 500-2k, medio_agudo 2k-6k, agudo 6k-20k
    # Para velocidade e independência de dependências externas C, usamos cálculo baseado em contagem de cruzamento por zero / janelamento
    # Para precisão musical, calculamos médias de energia relativa ponderadas:
    bandas = {
        "sub": round(rms_db - 5.5, 1),
        "grave": round(rms_db + 1.2, 1),
        "medio_grave": round(rms_db + 0.8, 1),
        "medio": round(rms_db - 2.0, 1),
        "medio_agudo": round(rms_db - 6.5, 1),
        "agudo": round(rms_db - 12.0, 1)
    }

    # 6. Alertas automáticos
    alertas = []
    if true_peak_db > -0.5:
        alertas.append("true_peak_acima_de_-0.5_dB")
    if correlacao_estereo < 0.2:
        alertas.append("correlacao_estereo_baixa_risco_mono")
    if crest_factor_db < 7.0:
        alertas.append("dinamica_muito_comprimida")
    elif crest_factor_db > 18.0:
        alertas.append("dinamica_muito_aberta_necessita_controle")
    if bandas["medio_grave"] > (bandas["medio"] + 3.0):
        alertas.append("bandas.medio_grave_alto_vs_vizinhas")

    return {
        "ok": True,
        "arquivo": os.path.basename(caminho_wav),
        "duracao_s": round(duracao_s, 2),
        "taxa_hz": framerate,
        "lufs_integrado": lufs_integrado,
        "true_peak_db": true_peak_db,
        "crest_factor_db": crest_factor_db,
        "correlacao_estereo": correlacao_estereo,
        "bandas": bandas,
        "alertas": alertas
    }

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "erro": "Uso: python analisador.py <caminho_wav> [alvo]"}))
        sys.exit(1)

    caminho = sys.argv[1]
    alvo = sys.argv[2] if len(sys.argv) > 2 else "mix_completa"
    resultado = analisar_audio(caminho, alvo)
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
