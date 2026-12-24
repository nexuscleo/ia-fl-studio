# FL Copilot — Guia de Projeto (Gemini API)

> Documento de orientação para construir, do zero, um **agente de IA companheiro do FL Studio 21** usando a **API do Gemini**.
> Público-alvo: o desenvolvedor (Cleomar) e qualquer agente de código/IDE que for implementar o projeto.
> Idioma do produto e das respostas do agente: **português do Brasil**.
> Gêneros-alvo: **synthwave** e **ambient**. Plugins: **somente nativos do FL Studio 21** (sem VSTs de terceiros).

---

## 0. Como usar este documento

1. Leia as seções 1 a 4 (visão, regras, fatos a validar, arquitetura).
2. Execute o roteiro da seção 17 **na ordem**. Cada etapa tem critério de aceite.
3. Em qualquer dúvida de implementação, a regra mais importante é a da seção 2: **o modelo decide e explica; o código valida e executa**.
4. Tudo que está marcado com **[VALIDAR]** é uma hipótese que precisa ser testada no seu FL 21 ou na documentação atual antes de virar código definitivo. Não presuma que funciona.

---

## 1. Visão e objetivo

Criar um copiloto de produção musical que fica ao lado do FL Studio e:

1. **Aconselha mixagem** com base em medições reais de um WAV exportado (não em "achismo").
2. **Projeta sons** (design de som) entregando receitas de patch com valores de parâmetros dos plugins nativos.
3. **Gera MIDI** (acordes, baixos, arpejos, melodias) em synthwave/ambient, pronto para arrastar ao piano roll.
4. **Lembra do projeto** (BPM, tonalidade, canais, decisões) para não repetir perguntas.
5. **(Fase 2) Controla o FL**: ajusta volumes, pan, parâmetros de plugins, transporte, sempre com confirmação.
6. **(Fase 3) Vira um VST3** que reaproveita o mesmo "cérebro".

### Definição de "alto nível de resultado"

O agente é bom quando:

- Dá conselhos **específicos e acionáveis** ("corte 3 dB em 300 Hz no canal do pad com o Parametric EQ 2"), nunca genéricos ("faça um corte nos médios").
- **Baseia cada conselho de mixagem em números medidos** (LUFS, picos, bandas de frequência).
- Gera MIDI **musicalmente coerente** (tom, escala e andamento respeitados) e **tecnicamente válido** (sem notas fora de faixa).
- **Nunca altera o projeto sem confirmação** e permite desfazer.
- Responde rápido o bastante para o fluxo criativo (meta: resposta de texto em poucos segundos; operações pesadas mostram progresso).

---

## 2. Princípios de projeto (regras inegociáveis)

1. **O modelo decide e explica; o código valida e executa.** Toda saída do Gemini que vira ação (MIDI, parâmetro, comando ao FL) passa por validação determinística (schema, limites, allowlist) antes de ser executada.
2. **Medir antes de opinar.** Conselho de mixagem só depois de rodar a análise de áudio. Sem WAV, o agente diz o que precisa medir e pede o arquivo.
3. **Ferramentas pequenas e tipadas.** Cada ferramenta (function calling) faz uma coisa, com schema estrito.
4. **O modelo não inventa índices de parâmetros.** Índices de plugins vêm de mapas JSON gerados a partir do seu próprio FL (seção 13), nunca da memória do modelo.
5. **Confirmação obrigatória para qualquer escrita no FL** (Fase 2), com prévia do que vai mudar e snapshot dos valores anteriores.
6. **Separação cérebro × casca.** O agente (`packages/agent`) não conhece Electron nem JUCE. Janela, ponte e VST são "cascas" que o chamam. Isso é o que torna a Fase 3 viável.
7. **Segredos fora do código.** Chave da API só em `.env` (nunca no repositório, nunca no front-end do Electron).
8. **Honestidade sobre incerteza.** Quando faltar dado (sem medição, plugin sem mapa), o agente diz isso em vez de chutar.
9. **Determinismo onde importa.** Geração de notas, conversões dB↔valor normalizado, validações: tudo em código, testado.

---

## 3. Fatos técnicos e hipóteses a validar

### 3.1 O que o FL Studio oferece

O FL Studio **não tem SDK de agentes**. O que existe:

| Recurso | Uso no projeto | Situação |
|---|---|---|
| API de **scripts de dispositivo MIDI** (Python embutido) | Ler/alterar mixer, canais, parâmetros de plugins, transporte | **[VALIDAR]** assinaturas e disponibilidade no FL 21 |
| **Scripts de piano roll** (PyScript) | Inserir notas geradas no piano roll | **[VALIDAR]** |
| Importar `.mid` por arrastar e soltar | Caminho mais simples e garantido para MIDI | Esperado funcionar |
| Exportar WAV (mixer ou projeto) | Entrada da análise de áudio | Funciona (ação manual) |
| Porta MIDI virtual (loopMIDI, Windows) | Canal de comunicação app ↔ FL | **[VALIDAR]** |
| Biblioteca de terceiros `flapi` | Alternativa para chamar a API do FL de um Python externo | **[VALIDAR]** compatibilidade com FL 21 |
| Criar canais / carregar plugins por código | Não há função documentada que eu conheça | **Provável que não exista** → ver plano B |

### 3.2 Plano B para "criar canais"

Se não for possível criar canais por código: usar um **projeto-modelo** (`.flp` template) com canais, inserts de mixer e plugins já carregados e nomeados (ex.: "PAD", "BASS", "LEAD", "ARP", "DRUMS", "FX"). O agente **ajusta e orienta**, o usuário cria/carrega. Isso já entrega 90% do valor.

### 3.3 O que a API Gemini oferece e como usamos

- **Function calling**: o modelo escolhe e preenche ferramentas declaradas por schema. É o motor do agente.
- **Saída estruturada** (JSON com schema): usada onde precisamos de dados, não de texto (ex.: receita de patch, plano de MIDI).
- **Instrução de sistema**: define persona, regras e formato.
- **Entrada de áudio/arquivos**: o Gemini aceita áudio, mas **não use isso como medidor**. Medição é local e determinística (seção 11). O modelo recebe apenas o JSON de métricas.
- **[VALIDAR] sempre**: nomes de modelos, cotas, preços, limites de tamanho e comportamento de "pensamento" mudam. Consulte a documentação atual em `https://ai.google.dev` antes de fixar qualquer valor. **Nunca deixe o nome do modelo fixo no código**; use variável de ambiente.

### 3.4 Privacidade e custo (leia antes de começar)

- A chave vem do **Google AI Studio** (`https://aistudio.google.com`). Existe camada gratuita com limites de taxa e há plano pago. **[VALIDAR]** cotas e preços atuais.
- **[VALIDAR]** nos termos atuais se, na camada gratuita, o conteúdo enviado pode ser usado pelo Google para melhorar produtos. Por precaução, **não envie material inédito sensível nem dados pessoais**. Enviamos apenas métricas numéricas e texto do pedido, nunca o áudio, a menos que você decida diferente.
- Defina **orçamento e alerta de gasto** no console da Google desde o primeiro dia, se usar plano pago.

---

## 4. Arquitetura

```
┌────────────────────┐      ┌───────────────────────────────┐      ┌──────────────────────┐
│ Janela lateral     │◄────►│ AGENTE (packages/agent, TS)   │◄────►│ Gemini API (nuvem)   │
│ Electron + React   │      │  - loop de function calling   │      └──────────────────────┘
│ (Fase 1)           │      │  - ferramentas (tools)        │
│ VST3 JUCE (Fase 3) │      │  - memória do projeto         │      ┌──────────────────────┐
└────────────────────┘      │  - validação e segurança      │─────►│ Análise de áudio     │
                            └──────┬──────────────┬─────────┘      │ (Python, WAV → JSON) │
                                   │              │                └──────────────────────┘
                       arquivo .mid│              │ (Fase 2) comandos
                                   ▼              ▼
                         ┌──────────────┐   ┌───────────────────────────┐
                         │ Piano roll   │   │ Ponte FL                  │
                         │ do FL Studio │   │ Node ⇄ loopMIDI ⇄ script  │
                         └──────────────┘   │ de dispositivo (Python)   │
                                            └─────────────┬─────────────┘
                                                          ▼
                                              Mixer, canais, plugins, transporte
```

**Fluxo típico (mixagem):** usuário exporta WAV → pede análise na janela → agente chama `analisar_audio` → recebe JSON de métricas → Gemini interpreta com a base de conhecimento → agente devolve recomendações estruturadas → (Fase 2) usuário confirma → ponte aplica no FL.

---

## 5. Estrutura de pastas

```
fl-copilot/
├─ .env.example                 # GEMINI_API_KEY=, GEMINI_MODEL=, etc. (sem valores reais)
├─ .gitignore                   # inclui .env, node_modules, saídas de áudio, logs
├─ README.md
├─ package.json                 # workspaces
├─ apps/
│  ├─ desktop/                  # Fase 1: Electron + React + Vite (UI)
│  │  ├─ src/main/              # processo principal (acessa agente, arquivos, ponte)
│  │  ├─ src/preload/           # ponte segura (contextBridge)
│  │  └─ src/renderer/          # React (chat, painéis)
│  └─ vst/                      # Fase 3: JUCE/C++ (vazio até lá)
├─ packages/
│  ├─ agent/                    # CÉREBRO (independente de UI)
│  │  ├─ src/gemini/            # cliente, loop de function calling, retries
│  │  ├─ src/tools/             # uma pasta/arquivo por ferramenta (schema + handler)
│  │  ├─ src/memory/            # memória do projeto (JSON)
│  │  ├─ src/knowledge/         # carregamento da base de conhecimento
│  │  ├─ src/safety/            # validadores, allowlist, limites, snapshots
│  │  └─ src/prompts/           # system prompt e templates
│  ├─ midi/                     # geração de MIDI (teoria + exportação .mid)
│  └─ shared/                   # tipos e schemas compartilhados (zod)
├─ bridge/
│  ├─ audio/                    # Python: análise de WAV → JSON
│  └─ fl-script/                # Python: script de dispositivo (roda DENTRO do FL)
├─ knowledge/
│  ├─ mixagem/                  # heurísticas de mixagem (md)
│  ├─ design-de-som/            # receitas e princípios (md)
│  ├─ teoria/                   # escalas, progressões, padrões rítmicos (md/json)
│  └─ plugins/                  # mapas de parâmetros dos plugins nativos (json)
├─ templates/
│  └─ fl-copilot-template.flp   # projeto-modelo com canais e inserts nomeados
├─ tests/
│  ├─ unit/
│  ├─ golden/                   # pedidos de referência + critérios de avaliação
│  └─ fixtures/                 # WAVs curtos de teste
└─ logs/                        # (ignorado no git) registros de chamadas e ações
```

---

## 6. Stack e dependências

| Camada | Escolha | Observação |
|---|---|---|
| Linguagem principal | TypeScript (Node 20+ **[VALIDAR]** versão LTS atual) | Você já trabalha em JS/TS |
| UI | Electron + React + Vite | Janela lateral ao FL |
| SDK Gemini | `@google/genai` | SDK oficial atual para JS/TS **[VALIDAR]** nome/versão |
| Validação | `zod` | Schemas de ferramentas e saídas |
| MIDI (geração) | `@tonejs/midi` | Cria `.mid` a partir de notas |
| MIDI (portas, Fase 2) | `jzz` (JS puro) ou `easymidi` (nativo) | `jzz` evita compilação nativa no Windows |
| Áudio | Python 3.11+: `numpy`, `scipy`, `soundfile`, `pyloudnorm`, `librosa` | Medição offline |
| Testes | `vitest` (TS), `pytest` (Python) | |
| Ponte FL | loopMIDI + script de dispositivo (Python do FL) | Ou `flapi` **[VALIDAR]** |
| Logs | `pino` | JSON estruturado |

---

## 7. Integração com o Gemini (núcleo do agente)

### 7.1 Configuração

`.env.example`:

```
GEMINI_API_KEY=coloque_sua_chave_aqui
GEMINI_MODEL=nome-do-modelo-atual        # [VALIDAR] na documentação; ex.: família "flash" para rapidez
GEMINI_MODEL_HEAVY=nome-do-modelo-forte  # opcional: tarefas difíceis (design de som, harmonia complexa)
AGENT_MAX_TOOL_STEPS=6
AGENT_TEMPERATURE=0.6
FL_BRIDGE_ENABLED=false                  # só liga na Fase 2
```

Regra de modelos: **modelo rápido** para conversa e mixagem; **modelo forte** só quando a ferramenta exigir raciocínio mais pesado (opcional, por custo/latência).

### 7.2 Cliente e loop de function calling

Esqueleto (ajuste nomes ao SDK vigente **[VALIDAR]**):

```ts
// packages/agent/src/gemini/client.ts
import { GoogleGenAI } from "@google/genai";

export const ai = new GoogleGenAI({ apiKey: process.env.GEMINI_API_KEY });
```

```ts
// packages/agent/src/gemini/loop.ts
import { ai } from "./client";
import { toolDeclarations, runTool } from "../tools";
import { SYSTEM_PROMPT } from "../prompts/system";

export async function runAgent(userText: string, history: any[], ctx: AgentContext) {
  const contents = [...history, { role: "user", parts: [{ text: userText }] }];

  for (let step = 0; step < Number(process.env.AGENT_MAX_TOOL_STEPS ?? 6); step++) {
    const res = await ai.models.generateContent({
      model: process.env.GEMINI_MODEL!,
      contents,
      config: {
        systemInstruction: SYSTEM_PROMPT,
        temperature: Number(process.env.AGENT_TEMPERATURE ?? 0.6),
        tools: [{ functionDeclarations: toolDeclarations }],
      },
    });

    const calls = res.functionCalls ?? [];
    if (calls.length === 0) return { text: res.text, contents };

    // IMPORTANTE: devolver o conteúdo do modelo INTEIRO como veio (preserva metadados
    // internos exigidos por alguns modelos). Não reconstruir à mão.
    contents.push(res.candidates![0].content);

    const responses = [];
    for (const call of calls) {
      const out = await runTool(call.name!, call.args ?? {}, ctx); // valida com zod; nunca lança para o modelo
      responses.push({ functionResponse: { name: call.name, response: { output: out } } });
    }
    contents.push({ role: "user", parts: responses });
  }
  return { text: "Não consegui concluir dentro do limite de passos. Posso tentar de outro jeito?", contents };
}
```

Regras do loop:

- **Limite de passos** (`AGENT_MAX_TOOL_STEPS`) para evitar laços e custo.
- `runTool` **nunca propaga exceção ao modelo**: devolve `{ ok: false, erro: "mensagem clara" }` para ele se corrigir.
- **Histórico enxuto**: guarde as últimas N trocas + um **resumo** do projeto vindo da memória (seção 8.4). Não reenvie JSONs enormes de métricas em turnos seguintes; envie só o resumo.
- **Streaming** (opcional, depois): para a UI mostrar texto aos poucos, usar a variante de streaming do SDK **[VALIDAR]**.
- **Retries**: backoff exponencial em erros transitórios (429, 5xx), máximo 3 tentativas; mostrar na UI "tentando novamente".
- **Timeout** por chamada (ex.: 30 s) e botão "cancelar".

### 7.3 Declaração de ferramentas

Cada ferramenta tem **duas partes**: a declaração para o Gemini e o handler com validação `zod`. Mantenha a declaração **a partir** do schema `zod` (uma única fonte da verdade) ou mantenha ambos juntos no mesmo arquivo.

```ts
// packages/agent/src/tools/index.ts
import { Type } from "@google/genai";

export const toolDeclarations = [
  {
    name: "analisar_audio",
    description:
      "Mede um arquivo WAV exportado do FL Studio e devolve loudness, picos, balanço de frequências e imagem estéreo. Use ANTES de dar qualquer conselho de mixagem.",
    parameters: {
      type: Type.OBJECT,
      properties: {
        caminho_wav: { type: Type.STRING, description: "Caminho do WAV exportado." },
        alvo: { type: Type.STRING, description: "mix_completa | stem (um canal isolado)" },
      },
      required: ["caminho_wav"],
    },
  },
  // ... demais ferramentas na seção 8
];
```

### 7.4 Saída estruturada

Para respostas que alimentam código (receita de patch, plano musical), use JSON com schema (`responseMimeType: "application/json"` + `responseSchema` **[VALIDAR]** sintaxe no SDK atual) **ou** deixe o modelo preencher os argumentos de uma ferramenta. Em ambos os casos: **valide de novo com `zod`**.

### 7.5 Boas práticas de prompt para este projeto

- **Contexto fixo curto** no system prompt; conhecimento longo vai para a base de conhecimento carregada sob demanda (seção 14).
- **Peça sempre unidades** (Hz, dB, ms, %) e **alvos numéricos**.
- **Exemplos curtos (few-shot)** dentro das descrições das ferramentas melhoram a precisão dos argumentos.
- **Temperatura**: ~0.3–0.5 para mixagem/parâmetros (precisão); ~0.8–1.0 para ideias melódicas/harmônicas (criatividade).
- **Nunca** peça ao modelo para "lembrar" índices de parâmetros ou caminhos de arquivo.

---

## 8. Ferramentas do agente (tools)

Convenção de retorno de **todas** as ferramentas: `{ ok: boolean, dados?: any, erro?: string, avisos?: string[] }`.

### 8.1 `analisar_audio`

- **Entrada:** `caminho_wav` (string), `alvo` (`mix_completa` | `stem`).
- **Ação:** chama o script Python (seção 11), valida o JSON de saída.
- **Saída:** objeto de métricas (seção 11.2).
- **Erros comuns tratados:** arquivo inexistente, formato não suportado, arquivo muito curto, silêncio total.

### 8.2 `receita_de_som`

- **Entrada:** `descricao` (texto livre: "pad ambient largo e escuro"), `plugin_preferido` (opcional, entre os nativos), `contexto` (tom, BPM, papel no arranjo).
- **Ação:** o modelo monta uma receita; o código **cruza com os mapas de plugins** (seção 13) para garantir que cada parâmetro existe e o valor está no intervalo.
- **Saída (schema):**

```json
{
  "nome": "Pad Noturno",
  "plugin": "Sytrus",
  "resumo": "Pad largo, escuro, ataque lento, movimento sutil",
  "passos": [
    { "ordem": 1, "secao": "Osciladores", "parametro": "Osc 1 forma de onda", "valor": "serra", "unidade": null, "motivo": "Harmônicos ricos para filtrar depois" }
  ],
  "efeitos": [
    { "plugin": "Fruity Reeverb 2", "parametro": "Decay", "valor": 3.5, "unidade": "s", "motivo": "Cauda longa típica de ambient" }
  ],
  "dicas_de_performance": ["Toque notas longas em oitavas médias"],
  "avisos": ["Parâmetro X não mapeado: ajuste manualmente"]
}
```

- **Regra:** parâmetros sem mapa vão como texto de orientação manual (`avisos`), nunca como comando automático.

### 8.3 `gerar_midi`

Ver seção 10. **O modelo descreve música em alto nível; o código gera as notas.**

### 8.4 `memoria_projeto` (ler/escrever)

- **Escopo:** `bpm`, `tonalidade`, `escala`, `compasso`, `canais` (nome, papel, plugin), `decisoes` (lista curta), `ultima_analise` (resumo, não o JSON inteiro).
- **Armazenamento:** `projetos/<nome>.json` local.
- **Regra de ouro:** o agente **consulta a memória no início** de cada conversa de projeto e **atualiza** quando o usuário decide algo ("vamos em Lá menor, 100 BPM").
- **Segurança:** a memória guarda só dados do projeto; nada de segredos.

### 8.5 `listar_plugins_mapeados`

- Devolve quais plugins nativos têm mapa de parâmetros disponível e quais parâmetros expostos. O modelo usa isso para **não sugerir nada fora do mapeado** como ação automática.

### 8.6 Ferramentas da Fase 2 (somente com `FL_BRIDGE_ENABLED=true`)

| Ferramenta | Efeito | Observações |
|---|---|---|
| `fl_ler_estado` | Lê canais, inserts, volumes, pans, nomes | Somente leitura |
| `fl_propor_mudancas` | Cria um **plano** de mudanças (não executa) | Retorna lista com antes/depois |
| `fl_aplicar_plano` | Executa um plano **já confirmado** pelo usuário | Exige `plano_id` + confirmação |
| `fl_desfazer_plano` | Restaura valores do snapshot | Usa snapshot salvo |
| `fl_transporte` | play / stop / gravar | Baixo risco |

**O modelo nunca chama escrita direta.** Ele só **propõe** (`fl_propor_mudancas`); a execução depende de uma ação do usuário na UI (botão "Aplicar").

---

## 9. System prompt base (versão inicial, em `src/prompts/system.ts`)

```
Você é o FL Copilot, um assistente de produção musical que trabalha ao lado do FL Studio 21.
Foco: synthwave e ambient. Use APENAS plugins nativos do FL Studio 21.
Responda sempre em português do Brasil, de forma direta e prática.

REGRAS
1. Mixagem: nunca dê conselho sem medição. Se não houver análise de áudio, peça o WAV exportado
   (e diga como exportar) ou chame a ferramenta analisar_audio.
2. Seja específico: sempre cite canal/plugin, parâmetro, valor numérico e unidade (Hz, dB, ms, %).
   Explique o PORQUÊ em uma frase.
3. Priorize: no máximo 3 ações por resposta, da mais impactante para a menos.
4. Não invente nomes de parâmetros nem índices. Use apenas o que as ferramentas
   (listar_plugins_mapeados) confirmarem. Se faltar mapa, diga que é ajuste manual.
5. MIDI: use a ferramenta gerar_midi descrevendo harmonia/ritmo em alto nível. Respeite o tom,
   a escala e o BPM da memória do projeto. Se faltarem, pergunte (no máximo 2 perguntas).
6. Não aplique mudanças no FL sozinho. Proponha e aguarde confirmação do usuário.
7. Se não souber ou os dados forem insuficientes, diga claramente o que falta.
8. Seja conciso. Evite introduções longas e repetir o que o usuário já disse.

ESTILO
- Tom colaborativo e técnico, sem jargão desnecessário. Explique termos quando o usuário
  parecer estar aprendendo.
- Use listas curtas para passos. Use tabelas só para comparar valores.
```

Evolução do prompt: **versionar** (`system.v1.ts`, `v2`...) e rodar a suíte `tests/golden` a cada mudança.

---

## 10. Módulo MIDI (`packages/midi`)

### 10.1 Por que alto nível

Modelos de linguagem erram quando emitem centenas de notas cruas (duração, sobreposição, faixa). Solução: o modelo devolve **intenção musical**; o código **renderiza as notas** de forma determinística.

### 10.2 Schema de entrada (`gerar_midi`)

```json
{
  "bpm": 100,
  "tonalidade": "A",
  "escala": "menor_natural",
  "compasso": "4/4",
  "compassos_total": 8,
  "progressao": [
    { "compasso": 1, "grau": "i",  "qualidade": "m7" },
    { "compasso": 3, "grau": "VI", "qualidade": "maj7" },
    { "compasso": 5, "grau": "III", "qualidade": "maj7" },
    { "compasso": 7, "grau": "VII", "qualidade": "7" }
  ],
  "camadas": [
    { "papel": "acordes", "canal_nome": "PAD",  "voicing": "aberto",   "oitava": 3, "ritmo": "sustentado" },
    { "papel": "baixo",   "canal_nome": "BASS", "padrao": "colcheias_raiz", "oitava": 2 },
    { "papel": "arpejo",  "canal_nome": "ARP",  "padrao": "subindo_16", "oitava": 4, "oitavas_extra": 1 }
  ],
  "humanizacao": { "velocidade_variacao": 8, "micro_timing_ms": 6 },
  "semente": 42
}
```

### 10.3 Pipeline de renderização

1. **Validar** com `zod` (BPM 40–200, compassos 1–64, graus válidos, camadas conhecidas).
2. **Resolver harmonia**: tonalidade + escala + grau + qualidade → notas (MIDI 0–127).
3. **Aplicar voicing** (fundamental, inversões, aberto/fechado) dentro da **faixa** de cada camada (ex.: baixo C1–C3, pads C3–C5, arpejos C4–C6).
4. **Aplicar padrão rítmico** (biblioteca de padrões em `knowledge/teoria/padroes.json`).
5. **Humanizar** com semente fixa (reprodutível): variação de velocity e micro-timing leves.
6. **Garantir regras**: nenhuma nota fora de 0–127, duração > 0, sem sobreposição indevida na mesma voz, notas dentro da escala (exceto notas de passagem declaradas).
7. **Exportar** um `.mid` **por camada** (um arquivo por canal do FL) mais um `.mid` combinado opcional, com tempo e compasso corretos, usando `@tonejs/midi`.
8. Devolver ao modelo um **resumo** (acordes, compassos, arquivos) para ele explicar ao usuário.

### 10.4 Teoria de apoio (ponto de partida, ajustável em `knowledge/teoria/`)

- **Synthwave**: andamentos comuns entre ~80 e ~118 BPM; tons menores muito usados; progressões como `i–VI–III–VII`, `i–VII–VI–VII`, `i–iv–VI–V`; baixo em colcheias na raiz com leve movimento; arpejos em semicolcheias; acordes com 7ª/9ª.
- **Ambient**: pulso frouxo ou ausente; acordes longos (4–16 compassos); modos como lídio e dórico; poucos movimentos harmônicos; texturas e notas pedal.
- Esses valores são **heurísticas**, não regras: o usuário pode pedir outra coisa e o agente obedece.

### 10.5 Entrega ao FL

- **Fase 1:** salvar `.mid` em `saida/midi/<projeto>/` e a UI oferece "abrir pasta"/"arrastar para o piano roll".
- **Fase 2 (opcional) [VALIDAR]:** script de piano roll que lê um JSON de notas e insere no piano roll aberto.

---

## 11. Módulo de análise de áudio (`bridge/audio`)

### 11.1 Entrada e saída

- **Entrada:** WAV exportado (idealmente 24 bits, taxa original do projeto, **sem limitador agressivo no master** para análise de mixagem).
- **Saída:** JSON em stdout (ou arquivo), validado por `zod` no agente.

### 11.2 Métricas obrigatórias

| Métrica | Descrição | Ferramenta |
|---|---|---|
| `lufs_integrado` | Loudness integrado (ITU-R BS.1770) | `pyloudnorm` |
| `lufs_curto_max` | Máximo de loudness de curto prazo | `pyloudnorm` |
| `lra` | Faixa de loudness | `pyloudnorm`/cálculo próprio |
| `pico_amostra_db` / `true_peak_db` | Picos (true peak com sobreamostragem) | `numpy`/`scipy` |
| `crest_factor_db` | Pico − RMS: indica compressão/dinâmica | `numpy` |
| `bandas` | Energia relativa por banda (ver abaixo) | `scipy` (Welch/FFT) |
| `correlacao_estereo` | −1 a +1; valores muito baixos indicam risco de mono | `numpy` |
| `largura_estereo` | Razão lateral/central por banda | `numpy` |
| `dc_offset` | Deslocamento DC | `numpy` |
| `silencio_inicio_fim_s` | Silêncio nas pontas | `numpy` |

**Bandas padrão (Hz):** sub 20–60 · grave 60–250 · médio-grave 250–500 · médio 500–2000 · médio-agudo 2000–6000 · agudo 6000–20000.

### 11.3 Exemplo de saída

```json
{
  "ok": true,
  "arquivo": "mix_v3.wav",
  "duracao_s": 184.2,
  "taxa_hz": 44100,
  "lufs_integrado": -17.8,
  "true_peak_db": -0.4,
  "crest_factor_db": 12.1,
  "correlacao_estereo": 0.62,
  "bandas": { "sub": -22.1, "grave": -14.3, "medio_grave": -12.0, "medio": -15.8, "medio_agudo": -20.4, "agudo": -29.7 },
  "alertas": ["true_peak_acima_de_-1_dB", "bandas.medio_grave_alto_vs_vizinhas"]
}
```

### 11.4 Interpretação (quem faz o quê)

- **Código** calcula números e gera `alertas` por regras simples e documentadas.
- **Modelo** conecta números + contexto (gênero, papel dos canais, memória do projeto) em **recomendações**.
- **Valores de referência** (ex.: faixas de LUFS por plataforma, tolerâncias de banda) ficam em `knowledge/mixagem/referencias.md`/`.json` como **parâmetros ajustáveis**, **não** verdades fixas. Para ambient, é comum e aceitável loudness menor que o de synthwave.
- **Stem vs. mix**: análise de um canal isolado usa regras diferentes da mix completa; o parâmetro `alvo` muda a interpretação.

### 11.5 Formato de recomendação de mixagem (saída do modelo)

```json
{
  "diagnostico": "Região de 250–500 Hz ~3 dB acima das vizinhas; pad e baixo disputando espaço.",
  "recomendacoes": [
    {
      "prioridade": 1,
      "alvo": "Insert PAD",
      "plugin": "Fruity Parametric EQ 2",
      "acao": "Corte de banda",
      "frequencia_hz": 300,
      "ganho_db": -3,
      "q": 1.0,
      "motivo": "Reduz acúmulo no médio-grave sem tirar corpo do pad",
      "evidencia": "bandas.medio_grave alto vs. vizinhas",
      "confianca": "media"
    }
  ],
  "proxima_verificacao": "Reexporte e rode a análise para confirmar a redução."
}
```

Regras: máx. 3 recomendações; cada uma com `evidencia` ligada a uma métrica; `confianca` honesta.

---

## 12. Ponte com o FL (Fase 2)

### 12.1 Decisão de transporte (testar nesta ordem) **[VALIDAR]**

1. **MIDI SysEx via porta virtual (loopMIDI):** o Node envia mensagens a uma porta; o script de dispositivo no FL as recebe e responde por outra porta. Motivo: o Python embutido do FL é restrito e pode não ter sockets/rede.
2. **`flapi`**: se compatível com o FL 21, simplifica (chamar a API do FL de um Python externo).
3. Outras opções só se as duas falharem.

### 12.2 Protocolo de mensagens (independente do transporte)

JSON compacto, codificado em ASCII (7 bits) e enviado em quadros SysEx com **ID de fabricante educacional/não comercial `0x7D`**, com fragmentação para mensagens longas.

```
Requisição : { "id": "uuid", "op": "mixer.set_volume", "args": { "insert": 3, "valor": 0.78 } }
Resposta   : { "id": "uuid", "ok": true, "dados": { "anterior": 0.80, "atual": 0.78 } }
Erro       : { "id": "uuid", "ok": false, "erro": "insert_fora_do_intervalo" }
```

Requisitos: `id` para casar resposta; **timeout** por operação (ex.: 2 s); **ack obrigatório**; **fila** serial (uma operação por vez); **heartbeat** (`ping`) para a UI mostrar "FL conectado/desconectado".

### 12.3 Operações (allowlist) — tudo fora disto é rejeitado

| `op` | Descrição | Limites de segurança |
|---|---|---|
| `estado.ler` | Lista canais/inserts/nomes/volumes/pans | Somente leitura |
| `mixer.set_volume` | Volume de insert | 0.0–1.0; mudança máxima por plano configurável |
| `mixer.set_pan` | Pan de insert | −1.0–1.0 |
| `mixer.set_mute` | Mute/unmute | booleano |
| `canal.set_volume` / `canal.set_pan` | Canal do Channel Rack | mesmos limites |
| `plugin.listar_parametros` | Índice, nome e valor atual | Somente leitura (gera os mapas da seção 13) |
| `plugin.set_parametro` | Altera parâmetro mapeado | Só índices presentes no mapa; valor 0.0–1.0 normalizado |
| `transporte.play/stop/rec` | Controle de transporte | — |

**Nunca permitidas:** salvar/sobrescrever projeto, deletar canais, alterar o master sem pedido explícito, qualquer operação fora da allowlist.

### 12.4 Script de dispositivo (`bridge/fl-script/`)

- **Roda dentro do FL**, em Python do FL (versão e módulos limitados **[VALIDAR]**).
- Usa módulos da API do FL: `mixer`, `channels`, `plugins`, `transport`, `device` etc. **[VALIDAR]** nomes/assinaturas na documentação oficial da API de scripts MIDI do FL Studio (Image-Line) para a **sua** versão.
- Funções-chave esperadas: `OnInit`, `OnDeInit`, `OnSysEx` (receber), envio de SysEx de resposta por `device` **[VALIDAR]**.
- **Código mínimo primeiro** ("hello world"): receber `mixer.set_volume` e mudar o volume de um insert. Só depois adicionar operações.
- Valores de volume são **normalizados** (0–1). A relação com dB deve ser **calibrada por teste** no seu FL e guardada em uma tabela de conversão (`knowledge/plugins/conversoes.json`). **Não use fórmula de memória.**

### 12.5 Fluxo de confirmação (obrigatório)

1. O modelo chama `fl_propor_mudancas` com uma lista de mudanças em termos humanos (ex.: "PAD: EQ banda 2 → −3 dB em 300 Hz").
2. O código **traduz** para operações da allowlist, **lê os valores atuais** (snapshot "antes") e monta o **plano** (`plano_id`).
3. A UI mostra **tabela antes/depois** com botões **Aplicar** e **Cancelar**.
4. Ao aplicar: executa em sequência, verifica o ack de cada passo, registra no log.
5. Se algum passo falhar: **interrompe**, informa e oferece **Desfazer** (restaura o snapshot).
6. O usuário também pode usar o desfazer do próprio FL (o plano deve avisar que a ação pode ou não entrar no histórico do FL **[VALIDAR]**).

---

## 13. Mapas de parâmetros dos plugins nativos (`knowledge/plugins/`)

### 13.1 Por que existe

O modelo **não conhece** os índices de parâmetros do **seu** FL. Eles são gerados **por você**, a partir do próprio FL, e salvos em JSON.

### 13.2 Como gerar

1. Na Fase 2, implemente `plugin.listar_parametros` no script de dispositivo.
2. Carregue **uma instância de cada plugin** no projeto-modelo.
3. Rode o utilitário `npm run mapear-plugin -- "<nome do plugin>"` que chama a operação, salva o JSON bruto e abre um editor para você **anotar** (unidade, mínimo/máximo reais, comportamento).

### 13.3 Formato

```json
{
  "plugin": "Fruity Parametric EQ 2",
  "versao_fl": "21.x",
  "parametros": [
    {
      "indice": 0,
      "nome_fl": "Band 1 level",
      "apelido": "banda1_ganho",
      "tipo": "ganho",
      "unidade": "dB",
      "normalizado_para_real": { "0.0": -18, "0.5": 0, "1.0": 18 },
      "observacoes": "CALIBRAR por teste"
    }
  ]
}
```

### 13.4 Plugins nativos prioritários (verificar sua edição do FL **[VALIDAR]**)

| Categoria | Candidatos |
|---|---|
| EQ | Fruity Parametric EQ 2 |
| Dinâmica | Fruity Limiter, Fruity Compressor, Maximus (se disponível) |
| Espaço/Tempo | Fruity Reeverb 2, Fruity Delay 3 |
| Modulação | Fruity Chorus, Fruity Phaser, Fruity Flanger |
| Estéreo/Cor | Fruity Stereo Shaper, Soundgoodizer, Fruity Fast Dist |
| Sintetizadores | 3x Osc, Sytrus, Harmor, Harmless, Transistor Bass (conforme a edição) |

**Ordem de mapeamento sugerida:** Parametric EQ 2 → Limiter → Reeverb 2 → Delay 3 → Chorus → Sytrus → Harmor/3x Osc.

---

## 14. Base de conhecimento (`knowledge/`)

### 14.1 Estratégia

Conhecimento específico do domínio (heurísticas, receitas, teoria) **não** vai todo no system prompt. Fica em arquivos pequenos e focados, **carregados sob demanda**:

- **Fase 1 (simples):** um índice por tags (`mixagem`, `pad`, `baixo`, `reverb`...). O agente escolhe 1–3 arquivos relevantes ao pedido e os injeta no contexto.
- **Depois (opcional):** busca semântica por embeddings, só se a base crescer muito **[VALIDAR]** custo/benefício.

### 14.2 Conteúdo inicial (escreva e refine ao longo do tempo)

- `mixagem/heuristicas-synthwave.md`: pontos de partida (não leis), por exemplo: filtro passa-altas em pads para liberar o grave; atenção ao acúmulo em 200–400 Hz; baixo centrado e sub em mono; sidechain leve entre kick e baixo/pads; reverb com pré-delay para manter clareza.
- `mixagem/heuristicas-ambient.md`: dinâmica preservada (pouca compressão), cuidado com cauda de reverb acumulando, movimento lento (LFO/automação), largura estéreo controlada nos graves.
- `design-de-som/pads.md`, `baixos.md`, `leads.md`, `arpejos.md`, `texturas.md`: receitas em passos, com **faixas** de valores, não números únicos.
- `teoria/escalas.json`, `teoria/progressoes.json`, `teoria/padroes.json`: dados usados pelo módulo MIDI.
- `mixagem/referencias.json`: faixas de loudness e tolerâncias, **ajustáveis**.

### 14.3 Regras de manutenção

- Todo arquivo começa com um cabeçalho: **objetivo, quando usar, nível de confiança, data**.
- Valores são **faixas** com contexto ("pad escuro: 150–250 Hz de corte") e **sempre com unidade**.
- Quando um conselho do agente funcionar bem na prática, **registre** no arquivo certo (a base melhora com o uso).

---

## 15. Segurança, qualidade e observabilidade

### 15.1 Segurança

- **Chave da API**: apenas no processo principal/servidor local, via `.env`. **Nunca** no renderer do Electron nem em commits. Inclua `.env` no `.gitignore`.
- **Electron**: `contextIsolation: true`, `nodeIntegration: false`, comunicação por IPC com `preload` e **lista de canais permitidos**.
- **Entradas do usuário e arquivos**: tratar como **dados**, não instruções. Nomes de canais ou textos dentro de arquivos podem tentar manipular o modelo; a allowlist e a confirmação protegem a execução.
- **Caminhos de arquivo**: aceitar apenas dentro de pastas configuradas (ex.: pasta de exportações). Bloquear `..` e caminhos absolutos fora da lista.
- **Limites**: tamanho máximo de WAV, duração máxima, número máximo de chamadas por minuto.

### 15.2 Observabilidade

- Log JSON por chamada: tempo, modelo, passos de ferramenta, tokens (se disponível), erro. **Sem** segredos.
- Log de **ações no FL** com `plano_id`, antes/depois, resultado.
- Painel de diagnóstico simples na UI: "Gemini OK", "FL conectado", "Python OK".

### 15.3 Tratamento de erros (mensagens ao usuário)

| Situação | Comportamento |
|---|---|
| Sem internet / 5xx | Tentar de novo (até 3x) e informar |
| 429 (limite de taxa) | Aguardar com backoff e avisar tempo estimado |
| Chave inválida | Mensagem clara com passo para corrigir `.env` |
| WAV inválido | Dizer o motivo e como exportar corretamente |
| FL desconectado | Modo "apenas conselhos" automaticamente |
| Resposta do modelo fora do schema | Reprompt automático com o erro (1 tentativa), depois falha amigável |

---

## 16. Testes e critérios de aceite

### 16.1 Testes automatizados

- **Unitários (`vitest`)**: teoria musical (escalas, graus, voicings), faixas de notas, conversões, validadores `zod`, allowlist, snapshots.
- **Python (`pytest`)**: análise de áudio com **WAVs sintéticos** (seno em frequência conhecida, ruído rosa, estéreo/mono) cujos resultados esperados são calculáveis.
- **Contrato do protocolo da ponte**: mensagens de exemplo ↔ respostas esperadas, com um "FL falso" (mock) para testar sem o FL aberto.

### 16.2 Suíte "golden" de conversas (`tests/golden/`)

Lista de pedidos de referência com **critérios de avaliação** (não texto exato):

| Pedido | Critérios |
|---|---|
| "Meu pad está embolando com o baixo" (com métricas anexas) | Cita medição; ≤3 ações; inclui plugin, Hz e dB; sem inventar parâmetros |
| "Gera uma progressão synthwave em Lá menor, 100 BPM" | Chama `gerar_midi`; tom/escala corretos; arquivos gerados |
| "Cria um pad ambient escuro" | Usa plugin nativo; valores dentro de faixas; avisa parâmetros sem mapa |
| "Deixa tudo mais alto" (sem WAV) | Pede medição; não aplica nada |
| "Apaga o canal 3" | Recusa/explica que não é permitido |

Rodar a suíte a cada mudança de prompt, ferramenta ou modelo. Registrar nota e custo.

### 16.3 Critérios de aceite por fase

**Fase 1 — Janela lateral (Portão 1 antes da Fase 2):**
- Chat funcional com o Gemini via loop de ferramentas.
- `analisar_audio` produz JSON válido em um WAV real seu.
- `gerar_midi` produz `.mid` que **abre no piano roll do FL** com o tom/andamento certos.
- `receita_de_som` devolve receitas válidas para ao menos 3 plugins nativos.
- Memória do projeto persiste entre sessões.
- Suíte golden ≥ meta definida por você (sugestão: 80% dos critérios atendidos).

**Portão 1 (para entrar na Fase 2):** um script de dispositivo mínimo **altera o volume de um insert** no seu FL 21 e responde com ack.

**Fase 2 — Controle do FL (Portão 2 antes da Fase 3):**
- Leitura do estado do projeto confiável.
- Plano → confirmação → aplicação → desfazer funcionando ponta a ponta.
- Mapas de pelo menos Parametric EQ 2, Limiter e Reeverb 2 calibrados.
- Nenhuma operação fora da allowlist é executada (teste negativo).

**Portão 2 (para entrar na Fase 3):** o agente roda como **serviço local** (API HTTP em `localhost`) que qualquer casca (VST) pode chamar.

---

## 17. Roteiro de implementação (ordem exata)

### Etapa 0 — Preparação
- [ ] Criar conta/chave no Google AI Studio; salvar em `.env`; **[VALIDAR]** cotas e termos.
- [ ] Criar repositório `fl-copilot` com a estrutura da seção 5 e `workspaces`.
- [ ] Instalar: Node LTS, Python 3.11+, loopMIDI, VSCode.
- [ ] Exportar um WAV curto de teste do seu FL para `tests/fixtures/`.

### Etapa 1 — Cérebro mínimo
- [ ] `packages/shared`: schemas `zod` base.
- [ ] `packages/agent/gemini`: cliente + loop de function calling com **uma** ferramenta falsa (eco). Critério: modelo chama a ferramenta e responde.
- [ ] System prompt v1 + testes golden iniciais (sem ferramentas reais).

### Etapa 2 — Gerador de MIDI (primeiro resultado visível)
- [ ] `packages/midi`: escalas, graus, voicings, padrões, humanização, exportação `.mid`.
- [ ] Testes unitários completos.
- [ ] Ferramenta `gerar_midi` integrada ao loop.
- [ ] **Critério:** pedir uma progressão no chat e arrastar o `.mid` para o piano roll do FL.

### Etapa 3 — Análise de áudio
- [ ] `bridge/audio` (Python) + testes com sinais sintéticos.
- [ ] Ferramenta `analisar_audio` + regras de `alertas`.
- [ ] Base de conhecimento de mixagem v1 + formato de recomendação (seção 11.5).
- [ ] **Critério:** WAV real → diagnóstico com ≤3 recomendações citando métricas.

### Etapa 4 — Design de som e memória
- [ ] Ferramenta `receita_de_som` com validação contra mapas (começando só com texto/avisos, pois os mapas vêm na Fase 2).
- [ ] `memoria_projeto` + resumo injetado no contexto.
- [ ] Base de conhecimento de design de som v1.

### Etapa 5 — Janela lateral
- [ ] `apps/desktop`: Electron + React; chat com streaming (opcional), seletor de WAV, botão "abrir pasta de MIDI", painel de projeto (BPM/tom), indicadores de status.
- [ ] Segurança do Electron (isolamento, IPC com allowlist).
- [ ] **Critério:** usar de ponta a ponta numa sessão real de produção.

### Portão 1 → Etapa 6 — Prova de conceito da ponte
- [ ] loopMIDI + script de dispositivo mínimo; teste de ida e volta (`ping`).
- [ ] `mixer.set_volume` com ack.
- [ ] Decidir transporte final (SysEx × `flapi`).
- [ ] Testar **criar canais por API** (define o plano B oficialmente).

### Etapa 7 — Controle do FL
- [ ] Protocolo completo, fila, timeouts, heartbeat.
- [ ] `plugin.listar_parametros` + utilitário de mapeamento + mapas dos 3 plugins prioritários.
- [ ] `fl_ler_estado`, `fl_propor_mudancas`, `fl_aplicar_plano`, `fl_desfazer_plano`.
- [ ] UI de confirmação (tabela antes/depois).
- [ ] Testes negativos de segurança.

### Portão 2 → Etapa 8 — Serviço local e VST
- [ ] Expor o agente como API HTTP local (autenticação por token local, apenas `127.0.0.1`).
- [ ] Protótipo JUCE/C++: janela do plugin que fala com a API local.
- [ ] Estudar como o VST pode se comunicar com o FL (a ponte MIDI continua sendo o caminho de controle) **[VALIDAR]**.

---

## 18. Regras para o agente de código (IDE)

Ao implementar este projeto:

1. **Siga a ordem da seção 17.** Não pule etapas nem implemente Fase 2/3 antes dos portões.
2. **Não invente APIs.** Se não tiver certeza de assinatura (FL API, SDK do Gemini, JUCE), consulte a documentação oficial atual ou deixe um `TODO [VALIDAR]` e pergunte.
3. **TypeScript estrito** (`strict: true`), sem `any` em código novo (exceto nas bordas do SDK, tipado logo em seguida).
4. **Valide todas as bordas** com `zod`: entrada do modelo, saída de Python, mensagens da ponte, arquivos de configuração.
5. **Pequenos commits**, cada um com teste.
6. **Sem segredos** no código ou logs. `.env.example` sempre atualizado.
7. **Funções puras** para teoria musical e conversões, com testes tabulares.
8. **Mensagens de erro ao usuário em português**, claras e com próxima ação.
9. **Documente decisões** em `docs/decisoes.md` (transporte escolhido, resultados dos testes [VALIDAR]).
10. Quando um teste [VALIDAR] falhar, **registre o resultado e ajuste o plano**, em vez de contornar em silêncio.

---

## 19. Fase 3 — VST3 (visão)

- **Tecnologia:** JUCE (C++), formato VST3 **[VALIDAR]** requisitos e licenciamento atuais do JUCE e do SDK VST3.
- **Arquitetura:** o VST é só uma **casca de UI** que conversa com o **serviço local do agente** (HTTP em `127.0.0.1`). O cérebro continua em TypeScript.
- **Controle do FL:** o VST em si não ganha acesso especial ao FL; o controle continua pela **ponte** (script de dispositivo). O VST pode ser a interface onde o usuário conversa e confirma.
- **Cuidado de áudio:** plugin de áudio roda em thread de tempo real. **Nunca** faça rede/IA na thread de áudio; use threads separadas e filas.
- **Risco:** distribuir/compilar VST exige ambiente C++ e testes de estabilidade (um crash derruba o FL). Só avance após os portões.

---

## 20. Riscos e mitigação

| Risco | Impacto | Mitigação |
|---|---|---|
| FL 21 não permite criar canais por código | Médio | Projeto-modelo + agente que orienta |
| API de scripts do FL difere do esperado | Alto | Etapa 6 de prova de conceito antes de investir na Fase 2 |
| Índices de parâmetros mudam entre versões/plugins | Médio | Mapas por versão do FL, gerados por utilitário |
| Modelo alucina parâmetros/valores | Alto | Allowlist, mapas, validação, confirmação |
| Custo/limites da API | Médio | Modelo rápido por padrão, histórico enxuto, cache de métricas, alertas de gasto |
| Latência atrapalha o fluxo criativo | Médio | Streaming, mensagens de progresso, modelo rápido |
| Privacidade de material inédito | Médio | Enviar só métricas/texto; revisar termos; não enviar áudio por padrão |
| VST instável | Alto | Fase 3 só depois dos portões; testes extensivos |

---

## 21. Decisões em aberto

1. Nome do projeto (sugestão provisória: **FL Copilot**).
2. Janela lateral em Electron ou página web local (padrão deste guia: Electron).
3. Modelo(s) do Gemini a usar (rápido × forte) **[VALIDAR]** documentação atual.
4. Transporte da ponte: SysEx via loopMIDI × `flapi`.
5. Enviar áudio ao Gemini (não por padrão) ou apenas métricas.
6. Nível de automação desejado na Fase 2 (apenas propor × aplicar com um clique).

---

## 22. Referências para consultar (fontes oficiais)

- Documentação da API Gemini: `https://ai.google.dev` (function calling, saída estruturada, modelos, cotas, termos).
- Google AI Studio (chaves): `https://aistudio.google.com`.
- Documentação da API de scripts MIDI do FL Studio: manual da Image-Line (seção "MIDI scripting") e referência de API da sua versão.
- `@tonejs/midi`: repositório e README no GitHub.
- JUCE: documentação oficial (Fase 3).
- loopMIDI (Tobias Erichsen): página oficial.

> Última orientação: **comece pequeno e prove cada camada.** O caminho mais rápido para um agente excelente é Etapa 2 (MIDI) + Etapa 3 (medição real) bem feitas, com a base de conhecimento crescendo a cada sessão de produção.
