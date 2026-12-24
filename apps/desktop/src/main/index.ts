import { app, BrowserWindow, ipcMain, shell } from "electron";
import * as path from "path";
import * as fs from "fs";
import { FLAgentMusic, MemoriaProjetoManager, ContextoAgente } from "@fl-agent-music/agent";

// Carregar variáveis de ambiente .env da raiz usando Node nativo ou fallback
function carregarEnv() {
  const caminhos = [
    path.resolve(process.cwd(), ".env"),
    path.resolve(process.cwd(), "../../.env"),
    path.resolve(__dirname, "../../../../.env")
  ];

  for (const c of caminhos) {
    if (fs.existsSync(c)) {
      try {
        if (typeof (process as any).loadEnvFile === "function") {
          (process as any).loadEnvFile(c);
        } else {
          const lines = fs.readFileSync(c, "utf-8").split("\n");
          for (const line of lines) {
            const trimmed = line.trim();
            if (trimmed && !trimmed.startsWith("#") && trimmed.includes("=")) {
              const [k, ...v] = trimmed.split("=");
              if (!process.env[k.trim()]) {
                process.env[k.trim()] = v.join("=").trim().replace(/^["']|["']$/g, "");
              }
            }
          }
        }
      } catch (e) {
        console.warn(`[fl_agent_music] Aviso ao ler .env em ${c}:`, e);
      }
    }
  }
}

carregarEnv();

let mainWindow: BrowserWindow | null = null;
const memoriaManager = new MemoriaProjetoManager(path.resolve(process.cwd(), "projetos"));
let agent = new FLAgentMusic();

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 480,
    height: 820,
    minWidth: 400,
    minHeight: 600,
    title: "fl_agent_music 🎹 — Janela Lateral",
    alwaysOnTop: true, // Mantém ao lado do FL Studio
    autoHideMenuBar: true,
    backgroundColor: "#121318",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false
    }
  });

  // Tenta carregar do src/renderer ou dist/renderer
  const htmlPath = fs.existsSync(path.join(__dirname, "../renderer/index.html"))
    ? path.join(__dirname, "../renderer/index.html")
    : path.resolve(process.cwd(), "src/renderer/index.html");

  mainWindow.loadFile(htmlPath);

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

app.whenReady().then(() => {
  createWindow();

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

// --- IPC Handlers Seguros ---
ipcMain.handle("obter-status", async () => {
  return {
    geminiConfigurado: agent.isConfigurado(),
    modelo: process.env.GEMINI_MODEL || "gemini-2.5-flash"
  };
});

ipcMain.handle("carregar-projeto", async (_event, nomeProjeto: string) => {
  const p = memoriaManager.carregar(nomeProjeto);
  return p;
});

ipcMain.handle("enviar-mensagem", async (_event, { nomeProjeto, mensagem, historico }) => {
  const ctx: ContextoAgente = {
    nomeProjeto,
    memoriaManager,
    diretorioSaidaMidi: path.resolve(process.cwd(), "saida/midi", nomeProjeto)
  };

  const resultado = await agent.executarTurno(mensagem, historico, ctx);
  const projetoAtualizado = memoriaManager.carregar(nomeProjeto);

  return {
    texto: resultado.texto,
    historico: resultado.historicoAtualizado,
    projeto: projetoAtualizado
  };
});

ipcMain.handle("abrir-pasta-midi", async (_event, nomeProjeto: string) => {
  const pasta = path.resolve(process.cwd(), "saida/midi", nomeProjeto);
  shell.openPath(pasta);
  return { ok: true, pasta };
});
