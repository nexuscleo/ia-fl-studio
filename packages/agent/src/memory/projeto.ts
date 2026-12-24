import * as fs from "fs";
import * as path from "path";
import { ProjetoMemoria, ProjetoMemoriaSchema } from "@fl-agent-music/shared";

export class MemoriaProjetoManager {
  private pastaProjetos: string;

  constructor(pastaProjetos = path.resolve(process.cwd(), "projetos")) {
    this.pastaProjetos = pastaProjetos;
    if (!fs.existsSync(this.pastaProjetos)) {
      fs.mkdirSync(this.pastaProjetos, { recursive: true });
    }
  }

  private getCaminho(nomeProjeto: string): string {
    const limpo = nomeProjeto.replace(/[^a-zA-Z0-9_-]/g, "_").toLowerCase();
    return path.join(this.pastaProjetos, `${limpo}.json`);
  }

  carregar(nomeProjeto: string): ProjetoMemoria {
    const caminho = this.getCaminho(nomeProjeto);
    if (!fs.existsSync(caminho)) {
      return {
        nome: nomeProjeto,
        compasso: "4/4",
        canais: [],
        decisoes: []
      };
    }

    try {
      const conteudo = fs.readFileSync(caminho, "utf-8");
      return ProjetoMemoriaSchema.parse(JSON.parse(conteudo));
    } catch {
      return {
        nome: nomeProjeto,
        compasso: "4/4",
        canais: [],
        decisoes: []
      };
    }
  }

  salvar(projeto: ProjetoMemoria): void {
    const valido = ProjetoMemoriaSchema.parse(projeto);
    const caminho = this.getCaminho(valido.nome);
    fs.writeFileSync(caminho, JSON.stringify(valido, null, 2), "utf-8");
  }

  gerarResumoContexto(projeto: ProjetoMemoria): string {
    const partes: string[] = [
      `Projeto: "${projeto.nome}"`,
      `BPM: ${projeto.bpm ?? "Indefinido"} | Tom: ${projeto.tonalidade ?? "Indefinido"} ${projeto.escala ?? ""}`.trim()
    ];

    if (projeto.canais.length > 0) {
      const listaCanais = projeto.canais.map((c) => `${c.nome} (${c.papel}${c.plugin ? ` - ${c.plugin}` : ""})`).join(", ");
      partes.push(`Canais: ${listaCanais}`);
    }

    if (projeto.decisoes.length > 0) {
      const ultimasDecisoes = projeto.decisoes.slice(-4).map((d) => `- ${d}`).join("\n");
      partes.push(`Decisões recentes:\n${ultimasDecisoes}`);
    }

    if (projeto.ultima_analise) {
      partes.push(
        `Última medição (${projeto.ultima_analise.arquivo}): LUFS=${projeto.ultima_analise.lufs_integrado}dB, TP=${projeto.ultima_analise.true_peak_db}dB`
      );
    }

    return partes.join("\n");
  }
}
