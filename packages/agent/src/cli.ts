import * as readline from "readline";
import * as path from "path";
import * as dotenv from "dotenv";
import { FLAgentMusic, MemoriaProjetoManager, ContextoAgente } from "../src/index.js";

// Carrega variáveis do .env da raiz do projeto
dotenv.config({ path: path.resolve(process.cwd(), ".env") });

async function main() {
  const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout
  });

  const question = (promptText: string): Promise<string> => {
    return new Promise((resolve) => rl.question(promptText, resolve));
  };

  console.log("=================================================");
  console.log("   🎹 FL_AGENT_MUSIC — Assistente FL Studio 21 🎛️    ");
  console.log("=================================================");
  console.log("Gêneros foco: Synthwave & Ambient");
  console.log("Plugins: Apenas nativos do FL Studio 21\n");

  const nomeProjetoInput = await question("Nome do projeto (ex: MeuNovoSynthwave): ");
  const nomeProjeto = nomeProjetoInput.trim() || "ProjetoPadrao";

  const memoriaManager = new MemoriaProjetoManager();
  const projeto = memoriaManager.carregar(nomeProjeto);
  console.log(`\n[Memória Carregada] Projeto "${projeto.nome}" (BPM: ${projeto.bpm ?? "não definido"}, Tom: ${projeto.tonalidade ?? "não definido"})`);

  const agent = new FLAgentMusic();
  if (agent.isConfigurado()) {
    console.log("✅ Conexão com Gemini configurada com sucesso!\n");
  } else {
    console.log("⚠️  GEMINI_API_KEY não encontrada no .env!");
    console.log("    (Configure no arquivo .env para respostas completas com IA).\n");
  }

  const ctx: ContextoAgente = {
    nomeProjeto,
    memoriaManager,
    diretorioSaidaMidi: path.resolve(process.cwd(), "saida/midi", nomeProjeto)
  };

  console.log("Comandos úteis para testar no chat:");
  console.log("  1. 'Crie uma progressão synthwave em Lá menor, 100 BPM para PAD, baixo e arpejo'");
  console.log("  2. 'Me dê uma receita de pad analógico escuro no Sytrus'");
  console.log("  3. 'analisar_audio tests/fixtures/test_sine_440.wav'");
  console.log("  4. Digite 'sair' para encerrar.\n");

  let historico: any[] = [];

  while (true) {
    const input = await question(`\n[${nomeProjeto}] Você > `);
    const textoLimpo = input.trim();

    if (!textoLimpo) continue;
    if (textoLimpo.toLowerCase() === "sair" || textoLimpo.toLowerCase() === "exit") {
      console.log("\nAté a próxima sessão de estúdio! 🎧");
      break;
    }

    try {
      console.log("⏳ Pensando e preparando ações...");
      const resultado = await agent.executarTurno(textoLimpo, historico, ctx);
      historico = resultado.historicoAtualizado;

      console.log(`\n🤖 fl_agent_music:\n${resultado.texto}\n`);
    } catch (err: any) {
      console.error(`\n❌ Erro ao processar turno: ${err.message}`);
    }
  }

  rl.close();
}

main().catch(console.error);
