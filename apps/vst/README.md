# fl_agent_music VST3 — Casca Nativa para FL Studio 21 (Fase 3)

Este diretório contém o projeto C++/JUCE do plugin **fl_agent_music.vst3**, projetado conforme a Seção 19 de `FL_GEMINI.md`:

- **Separação Cérebro × Casca**: o plugin VST3 é apenas a interface gráfica dentro do FL Studio 21. Toda a inteligência (Gemini, geração de MIDI, análise de áudio, memória de projeto) roda no serviço local TypeScript (`packages/agent/src/server.ts`) em `http://127.0.0.1:47832`.
- **Segurança em Tempo Real**: `processBlock` é um pass-through puro (zero alocações, zero locks, zero chamadas de rede). Todas as requisições HTTP rodam em thread separada (`AgentClient`).
- **Controle do FL Studio**: o VST3 não substitui a ponte MIDI (`bridge/fl-script/device_fl_agent_music_sysex.py`), que continua sendo o caminho oficial de controle do mixer/transporte.

---

## Pré-requisitos no Windows

Para compilar o `.vst3`, é necessário ter:

1. **Visual Studio 2022 Community** com a carga de trabalho **"Desenvolvimento para desktop com C++"** (MSVC v143 + Windows SDK + CMake).
   - *Observação*: Se o Visual Studio 2022 já estiver instalado sem o compilador C++, abra o **Visual Studio Installer** → **Modificar** → marque **Desenvolvimento para desktop com C++** e conclua a instalação.
2. **Git** (já disponível no sistema) para o CMake baixar o **JUCE 8.0.4** automaticamente via `FetchContent`.

---

## Como Compilar o `.vst3`

Com o **Visual Studio 2026** (ou 2022) com carga de trabalho C++, rode na pasta `apps\vst`:

```powershell
cd apps\vst
& "C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe" -B build -G "Visual Studio 18 2026" -A x64
& "C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe" --build build --config Release --target FLAgentMusicVST3_VST3
```

O arquivo compilado será gerado em:

```
apps\vst\build\FLAgentMusicVST3_artefacts\Release\VST3\fl_agent_music.vst3
```

Copie a pasta `fl_agent_music.vst3` para a pasta padrão de VST3 do Windows:

```
C:\Program Files\Common Files\VST3\
```

---

## Como Usar no FL Studio 21

1. Na raiz do projeto, compile e inicie o serviço local do agente (Portão 2):
   ```powershell
   pnpm run build
   pnpm run server
   ```
   O terminal exibirá a URL (`http://127.0.0.1:47832`) e o **Token** local (ou configure `FL_AGENT_TOKEN` no `.env`).
2. No **FL Studio 21**, vá em **Options → Manage plugins → Find installed plugins** para reconhecer `fl_agent_music.vst3`.
3. Carregue o **fl_agent_music** em qualquer slot de efeito do Mixer (ex.: Master ou um Insert auxiliar).
4. Cole o **Token** na barra superior do plugin e clique em **Reconectar**.
