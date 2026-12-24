// Notas base 0-11
export const NOTAS_BASE: Record<string, number> = {
  C: 0,
  "C#": 1,
  Db: 1,
  D: 2,
  "D#": 3,
  Eb: 3,
  E: 4,
  F: 5,
  "F#": 6,
  Gb: 6,
  G: 7,
  "G#": 8,
  Ab: 8,
  A: 9,
  "A#": 10,
  Bb: 10,
  B: 11
};

export const INTERVALOS_ESCALA: Record<string, number[]> = {
  maior: [0, 2, 4, 5, 7, 9, 11],
  menor_natural: [0, 2, 3, 5, 7, 8, 10],
  menor_harmonica: [0, 2, 3, 5, 7, 8, 11],
  dorico: [0, 2, 3, 5, 7, 9, 10],
  lidio: [0, 2, 4, 6, 7, 9, 11],
  mixolidio: [0, 2, 4, 5, 7, 9, 10]
};

export const INTERVALOS_QUALIDADE: Record<string, number[]> = {
  maj: [0, 4, 7],
  m: [0, 3, 7],
  dim: [0, 3, 6],
  aug: [0, 4, 8],
  maj7: [0, 4, 7, 11],
  m7: [0, 3, 7, 10],
  "7": [0, 4, 7, 10],
  maj9: [0, 4, 7, 11, 14],
  m9: [0, 3, 7, 10, 14],
  sus2: [0, 2, 7],
  sus4: [0, 5, 7]
};

export const GRAUS_MAP: Record<string, number> = {
  i: 0,
  I: 0,
  ii: 1,
  II: 1,
  iii: 2,
  III: 2,
  iv: 3,
  IV: 3,
  v: 4,
  V: 4,
  vi: 5,
  VI: 5,
  vii: 6,
  VII: 6
};

/**
 * Converte tonalidade, escala, grau e oitava em notas MIDI absolutas
 */
export function resolverNotasAcorde(
  tonalidade: string,
  escala: string,
  grauStr: string,
  qualidade: string,
  oitavaBase: number
): number[] {
  const rootNote = NOTAS_BASE[tonalidade];
  if (rootNote === undefined) {
    throw new Error(`Tonalidade inválida: ${tonalidade}`);
  }

  const intervalosEscala = INTERVALOS_ESCALA[escala];
  if (!intervalosEscala) {
    throw new Error(`Escala desconhecida: ${escala}`);
  }

  const grauIdx = GRAUS_MAP[grauStr];
  if (grauIdx === undefined || grauIdx >= intervalosEscala.length) {
    throw new Error(`Grau inválido para a escala: ${grauStr}`);
  }

  const semitomEscala = intervalosEscala[grauIdx];
  const fundamentalMidi = (oitavaBase + 1) * 12 + ((rootNote + semitomEscala) % 12);

  const intervalosQualidade = INTERVALOS_QUALIDADE[qualidade] || [0, 4, 7];
  return intervalosQualidade.map((intervalo) => fundamentalMidi + intervalo);
}

/**
 * Aplica Voicing (inversões, aberto/fechado)
 */
export function aplicarVoicing(
  notas: number[],
  voicing: "aberto" | "fechado" | "fundamental" | "inversao_1" | "inversao_2" = "fechado",
  oitavaMin = 0,
  oitavaMax = 127
): number[] {
  if (notas.length === 0) return [];
  let result = [...notas];

  if (voicing === "inversao_1" && result.length > 1) {
    const primeira = result.shift()!;
    result.push(primeira + 12);
  } else if (voicing === "inversao_2" && result.length > 2) {
    const p1 = result.shift()!;
    const p2 = result.shift()!;
    result.push(p1 + 12, p2 + 12);
  } else if (voicing === "aberto" && result.length >= 3) {
    // Drop 2 clássico: segunda voz mais alta desce uma oitava
    const idx = result.length - 2;
    result[idx] -= 12;
    result.sort((a, b) => a - b);
  }

  // Clamping seguro para não estourar faixa MIDI
  return result.map((n) => Math.max(0, Math.min(127, n)));
}
