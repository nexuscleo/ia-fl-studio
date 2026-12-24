import wave
import struct
import math
import os

def gerar_onda_senoidal(caminho, frequencia=440.0, duracao_s=1.0, taxa=44100, amplitude=0.5):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    n_amostras = int(taxa * duracao_s)
    with wave.open(caminho, 'wb') as wf:
        wf.setnchannels(2) # estéreo
        wf.setsampwidth(2) # 16-bit
        wf.setframerate(taxa)
        frames = bytearray()
        for i in range(n_amostras):
            t = float(i) / taxa
            val = int(amplitude * 32767.0 * math.sin(2.0 * math.pi * frequencia * t))
            # canal esquerdo e direito iguais (mono centrado)
            frames.extend(struct.pack('<hh', val, val))
        wf.writeframes(frames)
    print(f"WAV sintetizado gerado em: {caminho}")

if __name__ == "__main__":
    gerar_onda_senoidal("tests/fixtures/test_sine_440.wav", frequencia=440.0, duracao_s=1.5, amplitude=0.7)
