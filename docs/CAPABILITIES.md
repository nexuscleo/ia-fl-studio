# CAPABILITIES.md — Capacidades Verificadas do FL Studio 2026

> **Ambiente testado ao vivo:** `Producer Edition v26.2.3 [build 5893]` (`C:\Program Files\Image-Line\FL Studio 2026\FL64.exe`)
> **Versão da API de MIDI scripting:** **`46`**
> **Pasta de scripts real do usuário:** `C:\Users\clrtj\Documents\Image-Line\FL Studio\Settings\`
> **Transporte comprovado:** **MIDI SysEx puro via `loopMIDI`** (`[0xF0, 0x7D, DIR, ...JSON ASCII 7-bit..., 0xF7]`, `DIR=0x51` pedido / `0x52` resposta)
> **Referência aberta avaliada:** `flmcp-studio` (fLMCP, licença MIT) — estratégia **Inspecionar e Adaptar**.

Legenda:
- **SUPORTADO** — API oficial confirmada e testada no FL Studio real (`26.2.3.5893`, API `46`).
- **PARCIAL** — funciona com contorno ou exige etapa manual documentada.
- **IMPOSSÍVEL** — bloqueado pelo sandbox ou não exposto pela API oficial.
- **PENDENTE_TESTE** — API oficial confirmada nos stubs/docs, aguardando execução real.

---

## 1. Prova de Viabilidade (Fase 0) — Evidências Reais

| Teste obrigatório | Mecanismo | Status | Evidência real (`26.2.3.5893` / API `46`) |
|---|---|---|---|
| (a) Processo externo lê o estado do FL | `device_fl_agent_music.py` (`project.get_state`) via **SysEx** | **SUPORTADO** | Retornou `mixer_track_count: 18`, `channel_count: 5`, `pattern_count: 0`, `playlist_track_count: 500`, `tracks_preview` (`Master`, `Insert 1..7`) |
| (b) Altera volume no mixer e confirma por leitura | `mixer.setTrackVolume(1, v)` → `mixer.getTrackVolume(1)` | **SUPORTADO** | `SET: before=0.8, requested=0.55, after=0.55, confirmed=true` e `RESTORE: before=0.55, after=0.8, confirmed=true` |
| (c) Escreve acorde no Piano Roll | `fl_scripts/fl_agent_music.pyscript` (`flpianoroll.score.addNote`) | `PENDENTE_TESTE` | Script instalado em `...\Settings\Piano roll scripts\`; falta executar no Piano Roll (`Tools > Script > fl_agent_music`) |
| `OnIdle` dispara no FL 2026.2.3? | Contador `_on_idle_calls` no `ping` | **SUPORTADO** | `on_idle_calls: 1015` registrado no `ping` ao vivo |
| I/O de disco dentro de `device_*.py` | `os.makedirs()` / `open()` | **IMPOSSÍVEL** | Bloqueado pelo sandbox API v46: `SystemError: <built-in function mkdir> returned NULL without setting an exception` e `SystemError: <class '_io.FileIO'> returned NULL without setting an exception` |

---

## 2. Matriz por Domínio (FL Studio 2026.2.3 / API 46)

| Domínio | Recurso | Status | Observação |
|---|---|---|---|
| **Ponte / Sandbox** | Sockets, threads, `open()`, `os.makedirs()` no `device_*.py` | **IMPOSSÍVEL** | Bloqueados pelo sandbox da API v46 |
| **Ponte / Sandbox** | MIDI SysEx bidirecional (`device.midiOutSysex` + `OnSysEx`) | **SUPORTADO** | Testado ao vivo via porta única `loopMIDI` (`fl_agent_music`, mesmo `Port` em Input/Output, `Send master sync` **desmarcado**) |
| **Projeto** | Versão FL / API, estado geral | **SUPORTADO** | `ui.getVersion()`, `general.getVersion()` testados ao vivo |
| **Mixer** | `trackCount`, `getTrackName`, `getTrackVolume`, `setTrackVolume`, `getTrackPan`, `isTrackMuted` | **SUPORTADO** | Lidos e alterados ao vivo com confirmação |
| **Channel Rack** | `channelCount` | **SUPORTADO** | Retornou `5` no projeto padrão |
| **Patterns** | `patternCount`, `patternNumber` | **SUPORTADO** | Retornou `pattern_count: 0, pattern_current: 1` |
| **Playlist** | `trackCount` | **SUPORTADO** | Retornou `500` |
| **Transporte** | `isPlaying`, `isRecording` | **SUPORTADO** | Lidos ao vivo (`false`, `false`) |
| **Transporte** | Play, stop, gravar, loop, metrônomo, posição | `PENDENTE_TESTE` | Implementar na Fase 2 |
| **Mixer** | Pan, mute, solo, EQ nativo, envios, roteamento, medição de picos, até 25 slots | `PENDENTE_TESTE` | Implementar na Fase 2 |
| **Plugins** | Listar, ler/alterar parâmetros, trocar preset | `PENDENTE_TESTE` | Implementar na Fase 2 |
| **Piano Roll** | Ler, criar, editar, apagar, quantizar, transpor, humanizar, velocity | **PARCIAL** (`PENDENTE_TESTE`) | `flpianoroll` só existe dentro de `.pyscript` |
| **Playlist** | Posicionar clips na Playlist do projeto aberto | **IMPOSSÍVEL** | Não exposto pela API oficial; alternativa: cópia de `.flp` ou passo manual |
