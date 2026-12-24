import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { MemoriaProjetoManager } from "../../packages/agent/src/memory/projeto.js";
import { toolListarPluginsMapeados, toolReceitaSom } from "../../packages/agent/src/tools/index.js";
import * as fs from "fs";
import * as path from "path";

describe("Agente - Memória de Projeto e Ferramentas", () => {
  const testDir = path.resolve(process.cwd(), "projetos_teste");

  beforeEach(() => {
    if (!fs.existsSync(testDir)) fs.mkdirSync(testDir, { recursive: true });
  });

  afterEach(() => {
    if (fs.existsSync(testDir)) fs.rmSync(testDir, { recursive: true, force: true });
  });

  it("deve criar, persistir e carregar memória do projeto", () => {
    const manager = new MemoriaProjetoManager(testDir);
    const projeto = manager.carregar("Synthwave_Sunset");
    expect(projeto.nome).toBe("Synthwave_Sunset");

    projeto.bpm = 110;
    projeto.tonalidade = "D";
    projeto.escala = "menor_natural";
    projeto.decisoes.push("Pad com corte em 300Hz");
    manager.salvar(projeto);

    const recarregado = manager.carregar("Synthwave_Sunset");
    expect(recarregado.bpm).toBe(110);
    expect(recarregado.tonalidade).toBe("D");
    expect(recarregado.decisoes).toContain("Pad com corte em 300Hz");

    const resumo = manager.gerarResumoContexto(recarregado);
    expect(resumo).toContain("Synthwave_Sunset");
    expect(resumo).toContain("BPM: 110");
  });

  it("deve listar apenas plugins nativos suportados do FL Studio 21", async () => {
    const res = await toolListarPluginsMapeados();
    expect(res.ok).toBe(true);
    expect(res.dados).toContain("Fruity Parametric EQ 2");
    expect(res.dados).toContain("Sytrus");
    expect(res.dados).toContain("Fruity Reeverb 2");
  });

  it("deve validar receita de som nativa com sucesso", async () => {
    const payload = {
      nome: "Pad Noturno Ambient",
      plugin: "Sytrus",
      resumo: "Pad analógico escuro com ataque longo",
      passos: [
        { ordem: 1, secao: "Oscilador 1", parametro: "Forma de onda", valor: "serra", motivo: "Harmônicos ricos" }
      ],
      efeitos: [
        { plugin: "Fruity Reeverb 2", parametro: "Decay", valor: 4.5, unidade: "s", motivo: "Cauda imersiva" }
      ],
      dicas_de_performance: ["Tocar notas longas em oitavas C3-C5"],
      avisos: []
    };

    const res = await toolReceitaSom(payload, {} as any);
    expect(res.ok).toBe(true);
    expect(res.dados?.nome).toBe("Pad Noturno Ambient");
  });
});
