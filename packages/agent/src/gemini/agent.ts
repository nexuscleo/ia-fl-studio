import { GoogleGenAI } from "@google/genai";
import { SYSTEM_PROMPT } from "../prompts/system.js";
import { TOOL_DECLARATIONS, executarFerramenta, ContextoAgente } from "../tools/index.js";

export class FLAgentMusic {
  private ai: GoogleGenAI | null = null;
  private modelo: string;
  private temperatura: number;
  private maxPassos: number;

  constructor(apiKey?: string, modelo?: string) {
    const chave = apiKey || process.env.GEMINI_API_KEY;
    if (chave) {
      this.ai = new GoogleGenAI({ apiKey: chave });
    }
    this.modelo = modelo || process.env.GEMINI_MODEL || "gemini-2.5-flash";
    this.temperatura = Number(process.env.AGENT_TEMPERATURE ?? 0.6);
    this.maxPassos = Number(process.env.AGENT_MAX_TOOL_STEPS ?? 6);
  }

  isConfigurado(): boolean {
    return this.ai !== null;
  }

  async executarTurno(
    mensagemUsuario: string,
    historico: any[],
    ctx: ContextoAgente
  ): Promise<{ texto: string; historicoAtualizado: any[] }> {
    const projeto = ctx.memoriaManager.carregar(ctx.nomeProjeto);
    const resumoProjeto = ctx.memoriaManager.gerarResumoContexto(projeto);

    const instrucaoComContexto = `${SYSTEM_PROMPT}\n\n[MEMÓRIA ATUAL DO PROJETO]\n${resumoProjeto}`;

    // Fallback caso chave Gemini não esteja configurada no ambiente local
    if (!this.ai) {
      return {
        texto: `[fl_agent_music Local - Sem Chave Gemini Configurada em .env]\nRecebido: "${mensagemUsuario}". Configure GEMINI_API_KEY no arquivo .env para ativar a inteligência generativa com function calling. As ferramentas determinísticas (gerador de MIDI, analisador de WAV) estão 100% operacionais e testadas.`,
        historicoAtualizado: [...historico, { role: "user", parts: [{ text: mensagemUsuario }] }]
      };
    }

    const contents = [...historico, { role: "user", parts: [{ text: mensagemUsuario }] }];

    // Modelos com fallback automático em caso de 503 (alta demanda) ou instabilidade temporária
    const modelosTentativa = [
      this.modelo,
      "gemini-2.5-flash",
      "gemini-1.5-flash",
      "gemini-2.0-flash"
    ].filter((v, i, a) => a.indexOf(v) === i); // remove duplicatas

    for (let step = 0; step < this.maxPassos; step++) {
      let res: any = null;
      let ultimoErro: any = null;

      for (const mod of modelosTentativa) {
        // Tentativas com backoff para 503 / 429
        for (let tentativa = 1; tentativa <= 2; tentativa++) {
          try {
            res = await this.ai.models.generateContent({
              model: mod,
              contents,
              config: {
                systemInstruction: instrucaoComContexto,
                temperature: this.temperatura,
                tools: [{ functionDeclarations: TOOL_DECLARATIONS as any }]
              }
            });
            break; // Sucesso com este modelo
          } catch (err: any) {
            ultimoErro = err;
            const errMsg = String(err?.message || err);
            const is503OrRateLimit = errMsg.includes("503") || errMsg.includes("UNAVAILABLE") || errMsg.includes("429");
            
            if (is503OrRateLimit && tentativa < 2) {
              await new Promise((resolve) => setTimeout(resolve, 1500 * tentativa));
              continue;
            }
            break; // Tenta o próximo modelo
          }
        }
        if (res) break;
      }

      if (!res && ultimoErro) {
        const msg = String(ultimoErro?.message || ultimoErro);
        if (msg.includes("503") || msg.includes("UNAVAILABLE")) {
          return {
            texto: "⚠️ Os servidores do Gemini estão enfrentando uma alta demanda momentânea no modelo selecionado (código 503). O fl_agent_music tentou alternativas com backoff. Por favor, aguarde alguns segundos e tente novamente.",
            historicoAtualizado: contents
          };
        }
        if (msg.includes("403") || msg.includes("API_KEY_INVALID")) {
          return {
            texto: "❌ Erro de autorização com a chave da API (403). Verifique se a sua `GEMINI_API_KEY` no arquivo `.env` foi gerada no Google AI Studio (aistudio.google.com) e se o projeto possui a API Generative Language habilitada.",
            historicoAtualizado: contents
          };
        }
        throw ultimoErro;
      }

      const functionCalls = res.functionCalls ?? [];
      if (functionCalls.length === 0) {
        return {
          texto: res.text || "",
          historicoAtualizado: contents
        };
      }

      // Adiciona conteúdo do modelo ao histórico para manter integridade
      if (res.candidates && res.candidates[0]?.content) {
        contents.push(res.candidates[0].content);
      }

      // Executa as chamadas de ferramentas validadas determinísticamente
      const toolResponses = [];
      for (const call of functionCalls) {
        const out = await executarFerramenta(call.name!, call.args ?? {}, ctx);
        toolResponses.push({
          functionResponse: {
            name: call.name,
            response: { output: out }
          }
        });
      }
      contents.push({ role: "user", parts: toolResponses });
    }

    return {
      texto: "Não consegui concluir todas as operações no limite seguro de passos. Posso simplificar ou tentar de outra forma?",
      historicoAtualizado: contents
    };
  }
}
