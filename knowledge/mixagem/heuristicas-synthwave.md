# Heurísticas de Mixagem — Synthwave

> Objetivo: Referência prática para conselhos de mixagem em produções Synthwave / Retrowave no FL Studio 21.

## 1. Princípios Fundamentais
- **Kick e Baixo**: O kick eletrônico (estilo Linndrum ou sintetizado com pitch sweep rápido) disputa com o baixo (rolling bass de colcheias). 
  - Regra: Cortar sub grave do pad abaixo de 100-120 Hz.
  - Sidechain leve entre Kick e Baixo (-2 dB a -4 dB de ganho atenuado com Fruity Limiter).
- **Limpeza de Médio-Grave (250–500 Hz)**:
  - Sintetizadores polifônicos, pads analógicos e reverb tendem a acumular energia nessa região ("lama").
  - Ação: Cortes estreitos ou moderados com *Fruity Parametric EQ 2* em 300-400 Hz (-2 a -3 dB, Q ~ 1.2).
- **Espaço e Reverb**:
  - Reverbs com pré-delay de 15 ms a 35 ms (*Fruity Reeverb 2*) garantem que a transiente do synth/snare se destaque antes da cauda molhada.
  - Corte passa-altas na cauda de reverb em 200 Hz para evitar embolar graves.

## 2. Metas de Loudness e Dinâmica
- Mix pré-master (sem limitador): Pico máximo entre -6 dB e -3 dB True Peak; LUFS integrado em torno de -18 a -14 LUFS.
- Crest Factor saudável para a batida respirar: 10 dB a 14 dB.
