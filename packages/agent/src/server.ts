import * as http from "http";
import * as crypto from "crypto";
import * as path from "path";
import pino from "pino";
import { ChatRequestSchema } from "@fl-copilot/shared";
import { FLCopilotAgent } from "./gemini/copilot.js";
import { MemoriaProjetoManager } from "./memory/projeto.js";
import { ContextoAgente } from "./tools/index.js";

export interface CopilotServerOptions {
  port?: number;
  host?: string;
  token?: string;
  pastaProjetos?: string;
  diretorioSaidaMidi?: string;
  agent?: FLCopilotAgent;
}

export interface CopilotServerInstance {
  server: http.Server;
  port: number;
  host: string;
  token: string;
  close: () => Promise<void>;
}

const MAX_BODY_BYTES = 1024 * 1024; // 1 MB

function safeEqual(a: string, b: string): boolean {
  const bufA = Buffer.from(a, "utf8");
  const bufB = Buffer.from(b, "utf8");
  if (bufA.length !== bufB.length) return false;
  return crypto.timingSafeEqual(bufA, bufB);
}

function extrairToken(req: http.IncomingMessage): string | null {
  const headerToken = req.headers["x-copilot-token"];
  if (typeof headerToken === "string" && headerToken.trim()) {
    return headerToken.trim();
  }
  const auth = req.headers.authorization;
  if (typeof auth === "string" && auth.toLowerCase().startsWith("bearer ")) {
    return auth.slice(7).trim();
  }
  return null;
}

function enviarJson(res: http.ServerResponse, status: number, payload: unknown): void {
  const body = JSON.stringify(payload);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Content-Length": Buffer.byteLength(body, "utf8"),
    "Cache-Control": "no-store"
  });
  res.end(body);
}

function lerCorpoJson(req: http.IncomingMessage): Promise<unknown> {
  return new Promise((resolve, reject) => {
    let totalBytes = 0;
    const chunks: Buffer[] = [];

    req.on("data", (chunk: Buffer) => {
      totalBytes += chunk.length;
      if (totalBytes > MAX_BODY_BYTES) {
        req.destroy();
        reject(new Error("BODY_TOO_LARGE"));
        return;
      }
      chunks.push(chunk);
    });

    req.on("end", () => {
      const raw = Buffer.concat(chunks).toString("utf8").trim();
      if (!raw) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(raw));
      } catch {
        reject(new Error("INVALID_JSON"));
      }
    });

    req.on("error", (err) => reject(err));
  });
}

/**
 * Cria e inicia o servidor HTTP local (127.0.0.1) do FL Copilot (Portão 2 -> Fase 3 VST3).
 * Exige token local para qualquer operação além de GET /health.
 */
export async function createCopilotServer(
  options: CopilotServerOptions = {}
): Promise<CopilotServerInstance> {
  const host = options.host || "127.0.0.1";
  const requestedPort = options.port ?? Number(process.env.FL_COPILOT_PORT ?? 47832);
  const token =
    options.token ||
    process.env.FL_COPILOT_TOKEN ||
    crypto.randomBytes(24).toString("hex");

  const logger = pino({ name: "fl-copilot-server", level: process.env.LOG_LEVEL || "info" });
  const memoriaManager = new MemoriaProjetoManager(options.pastaProjetos);
  const agent = options.agent ?? new FLCopilotAgent();

  const server = http.createServer(async (req, res) => {
    const inicio = Date.now();
    const method = req.method || "GET";
    const urlObj = new URL(req.url || "/", `http://${host}`);
    const pathname = urlObj.pathname;

    try {
      // Healthcheck público (sem segredos) para a casca VST3 detectar se o serviço está no ar
      if (method === "GET" && pathname === "/health") {
        enviarJson(res, 200, {
          ok: true,
          status: "online",
          geminiConfigurado: agent.isConfigurado(),
          modelo: process.env.GEMINI_MODEL || "gemini-2.5-flash"
        });
        return;
      }

      // Demais rotas exigem token local válido
      const fornecido = extrairToken(req);
      if (!fornecido || !safeEqual(fornecido, token)) {
        logger.warn({ method, pathname }, "Tentativa de acesso não autorizada");
        enviarJson(res, 401, {
          ok: false,
          erro: "Não autorizado. Envie o token local no cabeçalho X-Copilot-Token ou Authorization: Bearer."
        });
        return;
      }

      if (method === "GET" && pathname.startsWith("/projeto/")) {
        const nomeBruto = decodeURIComponent(pathname.slice("/projeto/".length)).trim();
        if (!nomeBruto) {
          enviarJson(res, 400, { ok: false, erro: "Nome do projeto não informado." });
          return;
        }
        const projeto = memoriaManager.carregar(nomeBruto);
        enviarJson(res, 200, { ok: true, dados: projeto });
        return;
      }

      if (method === "POST" && pathname === "/chat") {
        let body: unknown;
        try {
          body = await lerCorpoJson(req);
        } catch (err: any) {
          if (err?.message === "BODY_TOO_LARGE") {
            enviarJson(res, 413, { ok: false, erro: "Corpo da requisição excede o limite de 1 MB." });
            return;
          }
          enviarJson(res, 400, { ok: false, erro: "JSON inválido no corpo da requisição." });
          return;
        }

        const parsed = ChatRequestSchema.safeParse(body);
        if (!parsed.success) {
          enviarJson(res, 400, {
            ok: false,
            erro: "Dados de entrada inválidos.",
            detalhes: parsed.error.issues.map((i) => `${i.path.join(".")}: ${i.message}`)
          });
          return;
        }

        const { nomeProjeto, mensagem, historico } = parsed.data;
        const ctx: ContextoAgente = {
          nomeProjeto,
          memoriaManager,
          diretorioSaidaMidi:
            options.diretorioSaidaMidi || path.resolve(process.cwd(), "saida/midi", nomeProjeto)
        };

        const resultado = await agent.executarTurno(mensagem, historico, ctx);
        logger.info(
          { nomeProjeto, duracaoMs: Date.now() - inicio },
          "Turno de chat concluído via API local"
        );
        enviarJson(res, 200, {
          ok: true,
          texto: resultado.texto,
          historicoAtualizado: resultado.historicoAtualizado
        });
        return;
      }

      enviarJson(res, 404, { ok: false, erro: `Rota não encontrada: ${method} ${pathname}` });
    } catch (err: any) {
      logger.error({ err: err?.message, method, pathname }, "Erro interno no servidor local");
      enviarJson(res, 500, {
        ok: false,
        erro: "Erro interno ao processar a requisição no FL Copilot."
      });
    }
  });

  await new Promise<void>((resolve, reject) => {
    server.once("error", reject);
    server.listen(requestedPort, host, () => {
      server.removeListener("error", reject);
      resolve();
    });
  });

  const addr = server.address();
  const actualPort = typeof addr === "object" && addr ? addr.port : requestedPort;

  return {
    server,
    port: actualPort,
    host,
    token,
    close: () =>
      new Promise<void>((resolve, reject) => {
        server.close((err) => (err ? reject(err) : resolve()));
      })
  };
}
