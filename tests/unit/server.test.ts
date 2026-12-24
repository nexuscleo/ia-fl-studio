import { describe, it, expect, beforeAll, afterAll } from "vitest";
import * as fs from "fs";
import * as path from "path";
import { createCopilotServer, CopilotServerInstance } from "../../packages/agent/src/server.js";
import { FLCopilotAgent } from "../../packages/agent/src/gemini/copilot.js";

describe("Serviço Local HTTP (Portão 2 -> VST3)", () => {
  const testDir = path.resolve(process.cwd(), "projetos_teste_server");
  const tokenTeste = "token-secreto-teste-vst3";
  let serverInst: CopilotServerInstance;
  let baseUrl: string;

  beforeAll(async () => {
    if (!fs.existsSync(testDir)) fs.mkdirSync(testDir, { recursive: true });
    // Agente sem chave Gemini (modo determinístico offline para teste de contrato HTTP)
    const agentOffline = new FLCopilotAgent("", "gemini-2.5-flash");
    // Garantir que não lê chave do ambiente durante o teste
    (agentOffline as any).ai = null;

    serverInst = await createCopilotServer({
      port: 0,
      host: "127.0.0.1",
      token: tokenTeste,
      pastaProjetos: testDir,
      agent: agentOffline
    });
    baseUrl = `http://${serverInst.host}:${serverInst.port}`;
  });

  afterAll(async () => {
    await serverInst.close();
    if (fs.existsSync(testDir)) fs.rmSync(testDir, { recursive: true, force: true });
  });

  it("deve responder GET /health com status online", async () => {
    const res = await fetch(`${baseUrl}/health`);
    expect(res.status).toBe(200);
    const json = (await res.json()) as any;
    expect(json.ok).toBe(true);
    expect(json.status).toBe("online");
  });

  it("deve bloquear rotas protegidas sem token (401)", async () => {
    const res = await fetch(`${baseUrl}/projeto/MeuProjeto`);
    expect(res.status).toBe(401);
    const json = (await res.json()) as any;
    expect(json.ok).toBe(false);
  });

  it("deve retornar memória do projeto com token válido", async () => {
    const res = await fetch(`${baseUrl}/projeto/MeuProjetoVST`, {
      headers: { "X-Copilot-Token": tokenTeste }
    });
    expect(res.status).toBe(200);
    const json = (await res.json()) as any;
    expect(json.ok).toBe(true);
    expect(json.dados.nome).toBe("MeuProjetoVST");
  });

  it("deve rejeitar POST /chat com payload inválido (400)", async () => {
    const res = await fetch(`${baseUrl}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${tokenTeste}`
      },
      body: JSON.stringify({ nomeProjeto: "MeuProjetoVST", mensagem: "" })
    });
    expect(res.status).toBe(400);
    const json = (await res.json()) as any;
    expect(json.ok).toBe(false);
  });

  it("deve processar POST /chat com token e payload válidos", async () => {
    const res = await fetch(`${baseUrl}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Copilot-Token": tokenTeste
      },
      body: JSON.stringify({
        nomeProjeto: "MeuProjetoVST",
        mensagem: "Olá FL Copilot"
      })
    });
    expect(res.status).toBe(200);
    const json = (await res.json()) as any;
    expect(json.ok).toBe(true);
    expect(typeof json.texto).toBe("string");
    expect(json.texto).toContain("FL Copilot Local");
    expect(Array.isArray(json.historicoAtualizado)).toBe(true);
  });
});
