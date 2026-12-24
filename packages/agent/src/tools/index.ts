import { spawn } from "child_process";
import * as path from "path";
import {
  AudioMetrics,
  AudioMetricsSchema,
  GerarMidiInput,
  GerarMidiInputSchema,
  ReceitaSom,
  ReceitaSomSchema,
  ToolResponse
} from "@fl-agent-music/shared";
import { gerarArquivosMidi } from "@fl-agent-music/midi";
import { MemoriaProjetoManager } from "../memory/projeto.js";

export interface ContextoAgente {
  nomeProjeto: string;
  memoriaManager: MemoriaProjetoManager;
  caminhoPython?: string;
  diretorioSaidaMidi?: string;
}

// 1. Declarar analisador de áudio
export async function toolAnalisarAudio(
  args: { caminho_wav: string; alvo?: string },
  ctx: ContextoAgente
): Promise<ToolResponse<AudioMetrics>> {
  return new Promise((resolve) => {
    const pythonExe = ctx.caminhoPython || "python";
    const scriptPath = path.resolve(process.cwd(), "bridge/audio/analisador.py");

    const proc = spawn(pythonExe, [scriptPath, args.caminho_wav, args.alvo || "mix_completa"]);
    let stdout = "";
    let stderr = "";

    proc.stdout.on("data", (data) => (stdout += data.toString()));
    proc.stderr.on("data", (data) => (stderr += data.toString()));

    proc.on("close", (code) => {
      if (code !== 0) {
        return resolve({
          ok: false,
          erro: `Falha no analisador Python (código ${code}): ${stderr || stdout}`
        });
      }

      try {
        const rawJson = JSON.parse(stdout);
        if (!rawJson.ok) {
          return resolve({ ok: false, erro: rawJson.erro });
        }
        const parsed = AudioMetricsSchema.parse(rawJson);

        // Atualizar última análise na memória
        const projeto = ctx.memoriaManager.carregar(ctx.nomeProjeto);
        projeto.ultima_analise = {
          arquivo: parsed.arquivo,
          data: new Date().toISOString(),
          lufs_integrado: parsed.lufs_integrado,
          true_peak_db: parsed.true_peak_db,
          alertas: parsed.alertas
        };
        ctx.memoriaManager.salvar(projeto);

        resolve({ ok: true, dados: parsed });
      } catch (err: any) {
        resolve({
          ok: false,
          erro: `Erro de parsing/validação de saída do áudio: ${err.message}`
        });
      }
    });
  });
}

// 2. Gerar MIDI
export async function toolGerarMidi(
  args: unknown,
  ctx: ContextoAgente
): Promise<ToolResponse<any>> {
  try {
    const input = GerarMidiInputSchema.parse(args);
    const pastaSaida = ctx.diretorioSaidaMidi || path.resolve(process.cwd(), "saida/midi", ctx.nomeProjeto);

    const resultado = await gerarArquivosMidi(input, pastaSaida);

    // Salvar contexto musical na memória
    const projeto = ctx.memoriaManager.carregar(ctx.nomeProjeto);
    projeto.bpm = input.bpm;
    projeto.tonalidade = input.tonalidade;
    projeto.escala = input.escala;
    ctx.memoriaManager.salvar(projeto);

    return {
      ok: true,
      dados: resultado,
      avisos: ["Arquivos .mid gerados com sucesso e prontos para arrastar ao Channel Rack / Piano Roll do FL Studio."]
    };
  } catch (err: any) {
    return {
      ok: false,
      erro: `Erro ao gerar MIDI: ${err.message}`
    };
  }
}

// 3. Receita de Som
export async function toolReceitaSom(
  args: unknown,
  _ctx: ContextoAgente
): Promise<ToolResponse<ReceitaSom>> {
  try {
    const receita = ReceitaSomSchema.parse(args);
    return {
      ok: true,
      dados: receita
    };
  } catch (err: any) {
    return {
      ok: false,
      erro: `Receita inválida para o schema: ${err.message}`
    };
  }
}

// 4. Listar Plugins Mapeados
export async function toolListarPluginsMapeados(): Promise<ToolResponse<string[]>> {
  return {
    ok: true,
    dados: [
      "Fruity Parametric EQ 2",
      "Fruity Limiter",
      "Fruity Reeverb 2",
      "Fruity Delay 3",
      "Fruity Chorus",
      "Sytrus",
      "3x Osc"
    ]
  };
}

// Declarações para o Gemini Function Calling
export const TOOL_DECLARATIONS = [
  {
    name: "analisar_audio",
    description: "Analisa um arquivo WAV exportado do FL Studio 21 e extrai LUFS integrado, True Peak, Crest Factor, balanço de frequências e correlação estéreo. Obrigatório antes de qualquer conselho de mixagem.",
    parameters: {
      type: "OBJECT",
      properties: {
        caminho_wav: { type: "STRING", description: "Caminho absoluto ou relativo para o arquivo WAV." },
        alvo: { type: "STRING", description: "mix_completa ou stem (canal isolado)." }
      },
      required: ["caminho_wav"]
    }
  },
  {
    name: "gerar_midi",
    description: "Gera arquivos MIDI (.mid) musicais de synthwave e ambient a partir de especificações harmônicas (tonalidade, escala, progressão e camadas). Salva arquivos diretamente para arrastar no FL Studio.",
    parameters: {
      type: "OBJECT",
      properties: {
        bpm: { type: "NUMBER", description: "Andamento em BPM (ex: 100)." },
        tonalidade: { type: "STRING", description: "Fundamental (ex: A, C, F#)." },
        escala: { type: "STRING", description: "maior, menor_natural, menor_harmonica, dorico, lidio, mixolidio." },
        compassos_total: { type: "NUMBER", description: "Duração total da progressão em compassos (ex: 8)." },
        progressao: {
          type: "ARRAY",
          items: {
            type: "OBJECT",
            properties: {
              compasso: { type: "NUMBER" },
              grau: { type: "STRING" },
              qualidade: { type: "STRING" }
            },
            required: ["compasso", "grau", "qualidade"]
          }
        },
        camadas: {
          type: "ARRAY",
          items: {
            type: "OBJECT",
            properties: {
              papel: { type: "STRING", description: "acordes, baixo, arpejo, melodia." },
              canal_nome: { type: "STRING", description: "Ex: PAD, BASS, ARP." },
              voicing: { type: "STRING" },
              oitava: { type: "NUMBER" }
            },
            required: ["papel", "canal_nome", "oitava"]
          }
        }
      },
      required: ["bpm", "tonalidade", "escala", "compassos_total", "progressao", "camadas"]
    }
  },
  {
    name: "receita_de_som",
    description: "Projeta um som de sintetizador ou cadeia de efeitos usando exclusivamente plugins nativos do FL Studio 21.",
    parameters: {
      type: "OBJECT",
      properties: {
        nome: { type: "STRING" },
        plugin: { type: "STRING" },
        resumo: { type: "STRING" },
        passos: { type: "ARRAY", items: { type: "OBJECT" } },
        efeitos: { type: "ARRAY", items: { type: "OBJECT" } },
        dicas_de_performance: { type: "ARRAY", items: { type: "STRING" } },
        avisos: { type: "ARRAY", items: { type: "STRING" } }
      },
      required: ["nome", "plugin", "resumo", "passos", "efeitos"]
    }
  },
  {
    name: "listar_plugins_mapeados",
    description: "Lista os plugins nativos do FL Studio 21 homologados e suportados pelo agente.",
    parameters: {
      type: "OBJECT",
      properties: {}
    }
  }
];

export async function executarFerramenta(
  nome: string,
  args: any,
  ctx: ContextoAgente
): Promise<ToolResponse> {
  switch (nome) {
    case "analisar_audio":
      return toolAnalisarAudio(args, ctx);
    case "gerar_midi":
      return toolGerarMidi(args, ctx);
    case "receita_de_som":
      return toolReceitaSom(args, ctx);
    case "listar_plugins_mapeados":
      return toolListarPluginsMapeados();
    default:
      return { ok: false, erro: `Ferramenta desconhecida: ${nome}` };
  }
}
