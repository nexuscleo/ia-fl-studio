# fl_agent_music — Guia de Referência e Domínio (FL Studio 2026)

> Documento enxuto preservando apenas o conhecimento de domínio útil do projeto anterior.
> Todas as especificações de FL Studio 21, Node/TypeScript, Electron e VST3 foram descartadas (backup na branch `legacy`).
> Fonte principal de arquitetura e requisitos: [`prompt_fl_agent_music26.md`](prompt_fl_agent_music26.md).
> Regras operacionais: [`AGENTS.md`](AGENTS.md).

---

## 1. Visão do Produto

O **`fl_agent_music`** é um agente de IA **ativo e autônomo** para o **FL Studio 2026 (26.2 ou mais novo)** em Windows 10/11, alimentado pela API do **Gemini** (`google-genai`).

- **Gêneros foco:** **synthwave** e **ambient** (mas flexível a outros pedidos).
- **Plugins prioritários:** plugins nativos do FL Studio 2026 (sem assumir índices de parâmetros de memória — sempre ler/validar via API).
- **Núcleo independente da interface:** Python 3.10+, consumido por janela desktop leve (`customtkinter`) e por servidor **MCP**.

---

## 2. Princípios de Domínio Preservados

1. **Medir antes de opinar.** Conselhos de mixagem e revisão do projeto sempre se baseiam em dados lidos do FL Studio (picos, volumes, rotas, EQ, notas reais) ou de medição de áudio objetiva (LUFS, true peak, crest factor, bandas de frequência, correlação estéreo).
2. **A modelo decide e explica; o código valida, executa e confirma.** Toda escrita no FL passa por validação de limites e **leitura de confirmação** após a execução.
3. **Nunca inventar nomes ou índices de parâmetros.** Quando um recurso não for exposto pela API, informar honestamente e entregar o passo manual mais curto.
4. **Honestidade sobre incerteza.** Se faltar dado (áudio, mapa de plugin, acesso ao Piano Roll), declarar claramente o que falta.
5. **Determinismo onde importa.** Geração de acordes, escalas, voicings, quantização, humanização e conversões numéricas ficam em código Python testado.

---

## 3. Heurísticas Musicais e de Mixagem (Pontos de Partida)

### Synthwave
- **Andamento típico:** ~80–118 BPM.
- **Harmonia:** tonalidades menores naturais/harmônicas; progressões comuns como `i–VI–III–VII`, `i–VII–VI–VII`, `i–iv–VI–V`; acordes com 7ª e 9ª.
- **Arranjo e ritmo:** baixo em colcheias na raiz com leve movimento; arpejos em semicolcheias; pads abertos sustentados.
- **Mixagem:**
  - Cortar sub-grave de pads abaixo de ~100–120 Hz para liberar espaço ao kick e baixo.
  - Atenção ao acúmulo em médio-grave (250–500 Hz) entre pads e reverb.
  - Baixo centrado e sub em mono; sidechain leve entre kick e baixo/pads.
  - Pré-delay no reverb (15–35 ms) para preservar transientes.
  - Referência pré-master: pico controlado (ex.: ≤ -3 dB TP), boa dinâmica (crest factor ~9–15 dB).

### Ambient
- **Andamento/pulso:** livre ou lento; acordes longos (4–16 compassos); modos lídio e dórico; notas pedal e texturas.
- **Mixagem:**
  - Preservar dinâmica (crest factor mais aberto, ~12–24 dB).
  - Controlar acúmulo de caudas de reverb/delay (passa-altas em ~150–250 Hz nos retornos e automação sutil).
  - Manter correlação estéreo saudável nos graves (≥ 0.35–0.40) para não cancelar em mono.

---

## 4. Integração com Gemini (`google-genai`)

- **SDK oficial:** `google-genai` (Python).
- **Configuração via `.env`:** `GEMINI_API_KEY`, `GEMINI_MODEL` (configurável; validar IDs disponíveis na conta via `client.models.list()`).
- **Function calling:** sempre devolver o conteúdo completo da resposta do modelo no histórico para preservar `thought_signature` (evita erro HTTP 400).
- **Parâmetros de geração:** **não usar** `temperature`, `top_p` ou `top_k`; usar `thinking_level` se necessário ajustar o raciocínio.
- **Eficiência:** carregar apenas as ferramentas do domínio da tarefa; tratar erro 429 com espera progressiva; exibir consumo de tokens por tarefa.
- **Privacidade:** enviar apenas os dados necessários do projeto. **Aviso:** na camada gratuita da API do Google, o conteúdo enviado pode ser usado pelo Google para melhorar produtos.

---

## 5. Segurança Específica (FL Studio 2026)

- Exigir **FL Studio 2026.2+** (aviso de segurança da Image-Line: `ans=1020`).
- Nenhuma porta de rede aberta para fora da máquina.
- Zero `eval`/`exec` de código gerado pelo modelo.
- Tratar nomes de tracks, canais, patterns e arquivos como **dados**, nunca instruções.
- Confirmação obrigatória para: apagar notas/patterns/automações, sobrescrever conteúdo existente ou salvar sobre o `.flp` original.
- Snapshot antes de cada tarefa que modifique o projeto.

---

## 6. Referências Oficiais

- Manual MIDI Scripting: https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/midi_scripting.htm
- Manual Piano Roll Scripting: https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/pianoroll_scripting_api.htm
- Stubs da API: https://il-group.github.io/FL-Studio-API-Stubs/
- fLMCP (referência MIT, FL 2024+ / testado no 26.2): https://pypi.org/project/flmcp-studio/
- Thought signatures (Gemini): https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/thought-signatures
- Aviso de segurança Image-Line: https://support.image-line.com/action/knowledgebase?ans=1020
