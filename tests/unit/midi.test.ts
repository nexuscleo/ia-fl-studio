import { describe, it, expect } from "vitest";
import { resolverNotasAcorde, aplicarVoicing } from "../../packages/midi/src/teoria.js";
import { GerarMidiInputSchema } from "../../packages/shared/src/schemas.js";

describe("Módulo MIDI - Teoria Musical e Resolução de Acordes", () => {
  it("deve resolver o acorde i (Am7) em Lá Menor Natural corretamente", () => {
    // Tonalidade A (Lá = 9). Escala menor natural: grau i é A.
    // Oitava 3: Fundamental A3 = (3 + 1)*12 + 9 = 57.
    // Qualidade m7: [0, 3, 7, 10] -> [57, 60 (C4), 64 (E4), 67 (G4)]
    const notas = resolverNotasAcorde("A", "menor_natural", "i", "m7", 3);
    expect(notas).toEqual([57, 60, 64, 67]);
  });

  it("deve resolver acorde VI (Fmaj7) em Lá Menor Natural", () => {
    // Escala menor natural: A(0), B(2), C(3), D(5), E(7), F(8), G(10).
    // Grau VI é F (Fá = 5). Oitava 3: Fundamental F3 = (3+1)*12 + 5 = 53.
    // maj7: [0, 4, 7, 11] -> [53, 57, 60, 64]
    const notas = resolverNotasAcorde("A", "menor_natural", "VI", "maj7", 3);
    expect(notas).toEqual([53, 57, 60, 64]);
  });

  it("deve aplicar inversões e voicing aberto sem estourar limites MIDI", () => {
    const notas = [60, 64, 67]; // C maior fundamental
    const inv1 = aplicarVoicing(notas, "inversao_1");
    expect(inv1).toEqual([64, 67, 72]);

    const aberto = aplicarVoicing(notas, "aberto");
    expect(aberto.length).toBe(3);
    aberto.forEach((n) => {
      expect(n).toBeGreaterThanOrEqual(0);
      expect(n).toBeLessThanOrEqual(127);
    });
  });

  it("deve validar schemas de entrada de geração de MIDI com Zod", () => {
    const payloadValido = {
      bpm: 100,
      tonalidade: "A",
      escala: "menor_natural",
      compasso: "4/4",
      compassos_total: 8,
      progressao: [
        { compasso: 1, grau: "i", qualidade: "m7" },
        { compasso: 5, grau: "VI", qualidade: "maj7" }
      ],
      camadas: [
        { papel: "acordes", canal_nome: "PAD", oitava: 3, voicing: "aberto" },
        { papel: "baixo", canal_nome: "BASS", oitava: 2 }
      ]
    };

    const parsed = GerarMidiInputSchema.parse(payloadValido);
    expect(parsed.bpm).toBe(100);
    expect(parsed.camadas.length).toBe(2);
  });
});
