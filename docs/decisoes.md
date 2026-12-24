# Registro de Decisões Arquiteturais — fl_agent_music

## Decisão 1: Arquitetura Monorepo e Separação Cérebro × Casca
- **Contexto**: O projeto prevê interface desktop Electron (Fase 1), controle por MIDI script (Fase 2) e casca VST3 em JUCE (Fase 3).
- **Decisão**: Dividido em `packages/shared`, `packages/midi`, `packages/agent`, `bridge/audio`, `bridge/fl-script` e `apps/desktop`.
- **Resultado**: `packages/agent` é agnóstico à interface gráfica, permitindo que a mesma lógica seja consumida pelo Electron ou por um micro-servidor local HTTP no futuro VST3.

## Decisão 2: Determinismo em Teoria Musical e Análise Acústica
- **Contexto**: Modelos LLM frequentemente alucinam números brutos de MIDI, frequências contínuas ou métricas de áudio.
- **Decisão**: 
  1. A geração de notas, voicings, arpejos e quantização ocorre no motor determinístico `@fl-agent-music/midi`.
  2. A análise de áudio (LUFS, True Peak, Crest Factor, FFT/bandas) ocorre em Python (`bridge/audio/analisador.py`).
  3. O modelo Gemini atua estritamente decidindo a intenção musical, interpretando os dados medidos e prescrevendo receitas.

## Decisão 3: Protocolo SysEx com Allowlist e Confirmação Obrigatória
- **Contexto**: Executar comandos dentro do FL Studio 21 sem confirmação pode corromper projetos e quebrar fluxos de trabalho.
- **Decisão**: Nenhuma escrita direta é permitida. A ponte MIDI SysEx (`0x7D`) restringe-se a operações na allowlist (`mixer.set_volume`, `mixer.set_pan`, transporte) e sempre passa por proposta -> confirmação explícita na UI -> execução com snapshot de valores anteriores para permitir desfazer.

## Decisão 4: Suporte Nativo a Synthwave e Ambient
- **Contexto**: Foco estrito em gêneros alvo usando apenas plugins nativos do FL Studio 21 (Sytrus, 3x Osc, Fruity Parametric EQ 2, Fruity Reeverb 2, Fruity Delay 3, Fruity Limiter).
- **Decisão**: Base de conhecimento estruturada em `knowledge/` com faixas paramétricas, diretrizes e mapas calibráveis.

## Decisão 5: Serviço Local HTTP (Portão 2) e Casca VST3 em JUCE 8
- **Contexto**: Avanço para a Fase 3 (`FL_GEMINI.md`, Seções 17 e 19) mantendo a regra de separação cérebro × casca.
- **Decisão**:
  1. Exposição do agente em `packages/agent/src/server.ts` estritamente em `127.0.0.1` com autenticação por token local (`X-FL-Agent-Token` / `Authorization: Bearer`) e validação Zod via `ChatRequestSchema`.
  2. Criação da casca VST3 em `apps/vst/` usando JUCE 8.0.4 (`FetchContent` via CMake), com `processBlock` pass-through puro e cliente HTTP assíncrono (`AgentClient`) em thread separada.
