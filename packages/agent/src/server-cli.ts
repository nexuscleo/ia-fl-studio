import * as fs from "fs";
import * as path from "path";
import * as dotenv from "dotenv";
import { createAgentServer } from "./server.js";

// Garante que o cwd aponte para a raiz do monorepo mesmo via `pnpm --filter`
if (!fs.existsSync(path.resolve(process.cwd(), "pnpm-workspace.yaml"))) {
  const raiz = path.resolve(process.cwd(), "../..");
  if (fs.existsSync(path.join(raiz, "pnpm-workspace.yaml"))) {
    process.chdir(raiz);
  }
}

dotenv.config({ path: path.resolve(process.cwd(), ".env") });

async function main() {
  const instancia = await createAgentServer();
  console.log("=================================================");
  console.log("   🎹 FL_AGENT_MUSIC — Serviço Local (Portão 2) 🎛️   ");
  console.log("=================================================");
  console.log(`URL:   http://${instancia.host}:${instancia.port}`);
  console.log(`Token: ${instancia.token}`);
  console.log("Rotas: GET /health | GET /projeto/:nome | POST /chat");
  console.log("Pressione Ctrl+C para encerrar.\n");

  const shutdown = async () => {
    await instancia.close();
    process.exit(0);
  };
  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
}

main().catch((err) => {
  console.error("Falha ao iniciar servidor local do fl_agent_music:", err);
  process.exit(1);
});
