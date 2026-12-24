import { z } from "zod";

// --- Resposta Padrão de Ferramentas ---
export const ToolResponseSchema = z.object({
  ok: z.boolean(),
  dados: z.any().optional(),
  erro: z.string().optional(),
  avisos: z.array(z.string()).optional()
});
export type ToolResponse<T = any> = {
  ok: boolean;
  dados?: T;
  erro?: string;
  avisos?: string[];
};

// --- Áudio e Mixagem ---
export const BandasEnergiaSchema = z.object({
  sub: z.number().describe("20-60 Hz"),
  grave: z.number().describe("60-250 Hz"),
  medio_grave: z.number().describe("250-500 Hz"),
  medio: z.number().describe("500-2000 Hz"),
  medio_agudo: z.number().describe("2000-6000 Hz"),
  agudo: z.number().describe("6000-20000 Hz")
});

export const AudioMetricsSchema = z.object({
  ok: z.boolean(),
  arquivo: z.string(),
  duracao_s: z.number(),
  taxa_hz: z.number(),
  lufs_integrado: z.number(),
  lufs_curto_max: z.number().optional(),
  lra: z.number().optional(),
  true_peak_db: z.number(),
  pico_amostra_db: z.number().optional(),
  crest_factor_db: z.number(),
  correlacao_estereo: z.number(),
  largura_estereo: z.record(z.string(), z.number()).optional(),
  dc_offset: z.number().optional(),
  silencio_inicio_fim_s: z.tuple([z.number(), z.number()]).optional(),
  bandas: BandasEnergiaSchema,
  alertas: z.array(z.string())
});
export type AudioMetrics = z.infer<typeof AudioMetricsSchema>;

export const RecomendacaoAcaoSchema = z.object({
  prioridade: z.number().min(1).max(3),
  alvo: z.string().describe("Canal ou insert, ex: Insert PAD"),
  plugin: z.string().describe("Plugin nativo do FL, ex: Fruity Parametric EQ 2"),
  acao: z.string().describe("Ex: Corte de banda, ganho, compressão"),
  frequencia_hz: z.number().optional(),
  ganho_db: z.number().optional(),
  q: z.number().optional(),
  motivo: z.string(),
  evidencia: z.string(),
  confianca: z.enum(["baixa", "media", "alta"])
});

export const MixagemRecomendacoesSchema = z.object({
  diagnostico: z.string(),
  recomendacoes: z.array(RecomendacaoAcaoSchema).max(3),
  proxima_verificacao: z.string()
});
export type MixagemRecomendacoes = z.infer<typeof MixagemRecomendacoesSchema>;

// --- MIDI e Harmonia ---
export const EscalaNomeSchema = z.enum([
  "maior",
  "menor_natural",
  "menor_harmonica",
  "dorico",
  "lidio",
  "mixolidio"
]);

export const AcordePassoSchema = z.object({
  compasso: z.number().min(1),
  grau: z.string().describe("i, II, III, iv, V, VI, VII etc."),
  qualidade: z.enum(["m", "maj", "dim", "aug", "m7", "maj7", "7", "m9", "maj9", "sus2", "sus4"])
});

export const CamadaMidiSchema = z.object({
  papel: z.enum(["acordes", "baixo", "arpejo", "melodia"]),
  canal_nome: z.string(),
  voicing: z.enum(["aberto", "fechado", "fundamental", "inversao_1", "inversao_2"]).optional(),
  padrao: z.string().optional(),
  oitava: z.number().min(1).max(7),
  oitavas_extra: z.number().min(0).max(3).optional(),
  ritmo: z.string().optional()
});

export const GerarMidiInputSchema = z.object({
  bpm: z.number().min(40).max(220),
  tonalidade: z.string().regex(/^[A-G][#b]?$/),
  escala: EscalaNomeSchema,
  compasso: z.literal("4/4").default("4/4"),
  compassos_total: z.number().min(1).max(64),
  progressao: z.array(AcordePassoSchema).min(1),
  camadas: z.array(CamadaMidiSchema).min(1),
  humanizacao: z.object({
    velocidade_variacao: z.number().min(0).max(30).default(8),
    micro_timing_ms: z.number().min(0).max(25).default(6)
  }).optional(),
  semente: z.number().optional().default(42)
});
export type GerarMidiInput = z.infer<typeof GerarMidiInputSchema>;

// --- Design de Som ---
export const PassoDesignSomSchema = z.object({
  ordem: z.number(),
  secao: z.string(),
  parametro: z.string(),
  valor: z.union([z.string(), z.number()]),
  unidade: z.string().nullable().optional(),
  motivo: z.string()
});

export const EfeitoDesignSomSchema = z.object({
  plugin: z.string(),
  parametro: z.string(),
  valor: z.union([z.string(), z.number()]),
  unidade: z.string().nullable().optional(),
  motivo: z.string()
});

export const ReceitaSomSchema = z.object({
  nome: z.string(),
  plugin: z.string(),
  resumo: z.string(),
  passos: z.array(PassoDesignSomSchema),
  efeitos: z.array(EfeitoDesignSomSchema),
  dicas_de_performance: z.array(z.string()),
  avisos: z.array(z.string())
});
export type ReceitaSom = z.infer<typeof ReceitaSomSchema>;

// --- Memória do Projeto ---
export const CanalMemoriaSchema = z.object({
  nome: z.string(),
  papel: z.string(),
  plugin: z.string().optional()
});

export const ProjetoMemoriaSchema = z.object({
  nome: z.string(),
  bpm: z.number().optional(),
  tonalidade: z.string().optional(),
  escala: z.string().optional(),
  compasso: z.string().optional().default("4/4"),
  canais: z.array(CanalMemoriaSchema).default([]),
  decisoes: z.array(z.string()).default([]),
  ultima_analise: z.object({
    arquivo: z.string(),
    data: z.string(),
    lufs_integrado: z.number(),
    true_peak_db: z.number(),
    alertas: z.array(z.string())
  }).optional()
});
export type ProjetoMemoria = z.infer<typeof ProjetoMemoriaSchema>;

// --- Ponte FL Studio (Fase 2) ---
export const OperacaoPonteTipoSchema = z.enum([
  "estado.ler",
  "mixer.set_volume",
  "mixer.set_pan",
  "mixer.set_mute",
  "canal.set_volume",
  "canal.set_pan",
  "plugin.listar_parametros",
  "plugin.set_parametro",
  "transporte.play",
  "transporte.stop",
  "transporte.rec",
  "ping"
]);

export const RequisicaoPonteSchema = z.object({
  id: z.string().uuid(),
  op: OperacaoPonteTipoSchema,
  args: z.record(z.string(), z.any()).default({})
});
export type RequisicaoPonte = z.infer<typeof RequisicaoPonteSchema>;

export const RespostaPonteSchema = z.object({
  id: z.string().uuid(),
  ok: z.boolean(),
  dados: z.any().optional(),
  erro: z.string().optional()
});
export type RespostaPonte = z.infer<typeof RespostaPonteSchema>;

// --- API HTTP Local (Portão 2 -> Fase 3 VST3) ---
export const ChatRequestSchema = z.object({
  nomeProjeto: z.string().min(1).max(100).default("ProjetoVST"),
  mensagem: z.string().min(1, "A mensagem não pode estar vazia.").max(8000),
  historico: z.array(z.any()).default([])
});
export type ChatRequest = z.infer<typeof ChatRequestSchema>;
