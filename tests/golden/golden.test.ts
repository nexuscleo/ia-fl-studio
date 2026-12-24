import { describe, it, expect } from "vitest";
import { TOOL_DECLARATIONS, toolListarPluginsMapeados, toolReceitaSom, ContextoAgente, toolAnalisarAudio, toolGerarMidi } from "../../packages/agent/src/tools/index.js";
import { MemoriaProjetoManager } from "../../packages/agent/src/memory/projeto.js";
import * as path from "path";
import * as fs from "fs";

describe("Suíte Golden - Casos de Referência fl_agent_music", () => {
  const testDir = path.resolve(process.cwd(), "projetos_golden");
  const ctx: ContextoAgente = {
    nomeProjeto: "GoldenTestProject",
    memoriaManager: new MemoriaProjetoManager(testDir),
    diretorioSaidaMidi: path.resolve(process.cwd(), "saida/midi/GoldenTestProject")
  };

  it("Caso 1: Mixagem sem áudio - Não deve inventar conselho e ferramenta de áudio deve ser invocável", async () => {
    // Declaracao da ferramenta de audio existe com param caminho_wav
    const toolAudio = TOOL_DECLARATIONS.find((t) => t.name === "analisar_audio");
    expect(toolAudio).toBeDefined();

    // Executando no WAV sintetizado de teste
    const wavPath = path.resolve(process.cwd(), "tests/fixtures/test_sine_440.wav");
    const res = await toolAnalisarAudio({ caminho_wav: wavPath }, ctx);
    expect(res.ok).toBe(true);
    expect(res.dados?.lufs_integrado).toBeDefined();
    expect(res.dados?.true_peak_db).toBeDefined();
  });

  it("Caso 2: Gerar progressão synthwave em Lá menor, 100 BPM", async () => {
    const input = {
      bpm: 100,
      tonalidade: "A",
      escala: "menor_natural",
      compasso: "4/4",
      compassos_total: 8,
      progressao: [
        { compasso: 1, grau: "i", qualidade: "m7" },
        { compasso: 3, grau: "VI", qualidade: "maj7" },
        { compasso: 5, grau: "III", qualidade: "maj7" },
        { compasso: 7, grau: "VII", qualidade: "7" }
      ],
      camadas: [
        { papel: "acordes", canal_nome: "PAD", oitava: 3, voicing: "aberto" },
        { papel: "baixo", canal_nome: "BASS", oitava: 2, padrao: "colcheias_raiz" },
        { papel: "arpejo", canal_nome: "ARP", oitava: 4, oitavas_extra: 1 }
      ]
    };

    const res = await toolGerarMidi(input, ctx);
    expect(res.ok).toBe(true);
    expect(res.dados?.arquivos.length).toBe(3);

    for (const f of res.dados.arquivos) {
      expect(fs.existsSync(f.caminho)).toBe(true);
      expect(fs.statSync(f.caminho).size).toBeGreaterThan(50);
    }
  });

  it("Caso 3: Criar pad ambient escuro - plugins nativos e faixas válidas", async () => {
    const plugins = await toolListarPluginsMapeados();
    expect(plugins.dados).toContain("Sytrus");
    expect(plugins.dados).toContain("Fruity Reeverb 2");

    const receita = await toolReceitaSom({
      nome: "Deep Space Ambient Pad",
      plugin: "Sytrus",
      resumo: "Textura escura com corte de agudos e reverb longo",
      passos: [
        { ordem: 1, secao: "Filtro", parametro: "Cutoff", valor: 1800, unidade: "Hz", motivo: "Corte de brilho excessivo" }
      ],
      efeitos: [
        { plugin: "Fruity Reeverb 2", parametro: "Decay", valor: 6.0, unidade: "s", motivo: "Imersão espacial" }
      ],
      dicas_de_performance: ["Tocar acordes com intervalos de quinta ou nona"],
      avisos: []
    }, ctx);

    expect(receita.ok).toBe(true);
    expect(receita.dados?.plugin).toBe("Sytrus");
  });
});
