# CAPABILITIES.md — Capacidades Verificadas do FL Studio 2026

> **Ambiente auditado:** FL Studio `26.2.1.5875` (`C:\Program Files\Image-Line\FL Studio 2026\FL64.exe`)
> **Pasta de scripts do usuário:** `C:\Users\clrtj\OneDrive\Documentos\Image-Line\FL Studio\Settings\`
> **IPC planejado:** `%LOCALAPPDATA%\fl_agent_music\ipc` (fora do OneDrive) + sinal MIDI (`loopMIDI`)
> **Referência aberta avaliada:** `flmcp-studio` (fLMCP, licença MIT) — estratégia **Inspecionar e Adaptar**.

Legenda:
- **SUPORTADO** — API oficial confirmada e testada no FL Studio real (`26.2.1.5875`).
- **PARCIAL** — funciona com contorno ou exige etapa manual documentada.
- **IMPOSSÍVEL** — não exposto pela API oficial; usar passo manual ou alternativa segura.
- **PENDENTE_TESTE** — API oficial confirmada nos stubs/docs, aguardando execução real no FL `26.2.1.5875`.

---

## 1. Prova de Viabilidade (Fase 0)

| Teste obrigatório | Mecanismo | Estado | Evidência |
|---|---|---|---|
| (a) Processo externo lê o estado do FL | `device_fl_agent_music.py` (`project.get_state`) via JSON + loopMIDI | `PENDENTE_TESTE` | Script pronto em `fl_scripts/device_fl_agent_music.py`; falta instalar e executar no FL 26.2.1 aberto |
| (b) Altera volume no mixer e confirma por leitura | `mixer.setTrackVolume(i, v)` → `mixer.getTrackVolume(i)` | `PENDENTE_TESTE` | Readback `before`/`after`/`confirmed` implementado |
| (c) Escreve acorde no Piano Roll | `fl_scripts/fl_agent_music.pyscript` (`flpianoroll.score.addNote`) | `PENDENTE_TESTE` | Acorde Am7 implementado com dump de confirmação em `pianoroll_state.json` |
| Verificar se `OnIdle` dispara no FL 2026.2 | Contador `_on_idle_calls` no `heartbeat.json` | `PENDENTE_TESTE` | Script contabiliza `OnIdle`, `OnMidiMsg`, `OnSysEx` e `OnRefresh` |

---

## 2. Matriz por Domínio (FL Studio 2026.2)

| Domínio | Recurso | Status inicial | Observação / Contorno |
|---|---|---|---|
| **Ponte / Sandbox** | Sockets e threads dentro do FL | **IMPOSSÍVEL** | Python interno do FL 2025/2026 é isolado; usar arquivos JSON + sinal MIDI (`loopMIDI`) |
| **Ponte / Sandbox** | Leitura/escrita de arquivos (`open`) | `PENDENTE_TESTE` | Confirmado pelo fLMCP no FL 26.2; validar em `%LOCALAPPDATA%\fl_agent_music\ipc` |
| **Projeto** | Versão FL / API, estado geral, BPM | `PENDENTE_TESTE` | `ui.getVersion()`, `general.getVersion()`, `mixer.getCurrentTempo()` (confirmar assinatura nos stubs) |
| **Transporte** | Play, stop, gravar, loop, metrônomo, posição | `PENDENTE_TESTE` | Módulo `transport` |
| **Channel Rack** | Listar, nomear, colorir, volume, pan, mute, solo, rotear, step sequencer | `PENDENTE_TESTE` | Módulo `channels` |
| **Patterns** | Listar, selecionar, renomear, colorir, duplicar (`clonePattern`) | `PENDENTE_TESTE` | Módulo `patterns` (atenção: **1-indexado**, diferente de `mixer`/`channels`) |
| **Mixer** | Volume, pan, mute, solo, EQ nativo, envios, roteamento, medição de picos | `PENDENTE_TESTE` | Módulo `mixer`; FL 26.2 suporta até 25 slots de efeito por track (validar na prática) |
| **Plugins** | Listar, ler e alterar parâmetros, trocar preset | `PENDENTE_TESTE` | Módulo `plugins`; nunca assumir índices de memória |
| **Plugins** | Carregar efeitos/instrumentos por nome | `PENDENTE_TESTE` | Investigar contorno no FL 26.2 / fLMCP; se indisponível, documentar passo manual |
| **Piano Roll** | Ler, criar, editar, apagar, quantizar, transpor, humanizar, velocity | **PARCIAL** (`PENDENTE_TESTE`) | `flpianoroll` só existe dentro de `.pyscript`. Disparo pode exigir ação manual (`Tools > Script`) ou atalho (`Ctrl+Alt+Y`) |
| **Playlist / Arranjo** | Nomear tracks, mute/solo, marcadores, navegação | `PENDENTE_TESTE` | Módulo `playlist` / `arrangement` |
| **Playlist / Arranjo** | Posicionar clips na Playlist do projeto aberto | **IMPOSSÍVEL** | Não exposto pela API oficial; alternativa futura: edição de **cópia** de `.flp` ou passo manual |
| **Renderização / Áudio** | Renderizar WAV pela linha de comando | `PENDENTE_TESTE` | Investigar flags CLI do `FL64.exe` no FL 26.2.1 |
| **Automação de GUI** | Teclado/mouse | **DESLIGADO POR PADRÃO** | Último recurso apenas com consentimento explícito (`FL_ALLOW_GUI_AUTOMATION=false`) |

---

## 3. Como executar os testes reais da Fase 0

1. Copie `fl_scripts/device_fl_agent_music.py` para:
   `C:\Users\clrtj\OneDrive\Documentos\Image-Line\FL Studio\Settings\Hardware\fl_agent_music\device_fl_agent_music.py`
2. Copie `fl_scripts/fl_agent_music.pyscript` para:
   `C:\Users\clrtj\OneDrive\Documentos\Image-Line\FL Studio\Settings\Piano roll scripts\fl_agent_music.pyscript`
3. Abra o **FL Studio 2026 (`26.2.1.5875`)**, configure em `Options > MIDI Settings` uma porta virtual `loopMIDI` (ex.: `fl_agent_music`) apontando para o controller script `fl_agent_music`.
4. Rode `python scripts/diagnosticar.py --probe` para validar leitura de estado (a), e execute o teste de volume no mixer (b).
5. Abra um Piano Roll, execute `Tools > Script > fl_agent_music` e valide a gravação de `Am7` + leitura em `%LOCALAPPDATA%\fl_agent_music\ipc\pianoroll_state.json` (c).
6. Após os testes reais, atualize cada item de `PENDENTE_TESTE` para `SUPORTADO`, `PARCIAL` ou `IMPOSSÍVEL` com a evidência exata.
