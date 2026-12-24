import { Midi } from "@tonejs/midi";
import { GerarMidiInput, GerarMidiInputSchema } from "@fl-agent-music/shared";
import { resolverNotasAcorde, aplicarVoicing } from "./teoria.js";
import * as fs from "fs";
import * as path from "path";

export interface NotaMidiRender {
  midi: number;
  time: number; // em segundos
  duration: number; // em segundos
  velocity: number; // 0.0 a 1.0
}

export interface ResultadoGeracaoMidi {
  arquivos: { papel: string; canal_nome: string; caminho: string }[];
  resumo_musical: {
    tonalidade: string;
    escala: string;
    bpm: number;
    total_compassos: number;
    camadas: string[];
  };
}

// Pseudo gerador pseudo-aleatório determinístico (LCG) com semente
function createRng(seed: number) {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

export function renderizarCamadaMidi(
  input: GerarMidiInput,
  camadaIdx: number
): NotaMidiRender[] {
  const camada = input.camadas[camadaIdx];
  const rng = createRng(input.semente ? input.semente + camadaIdx * 101 : 42);

  const segundosPorTempo = 60 / input.bpm;
  const segundosPorCompasso = segundosPorTempo * 4; // 4/4
  const notasRenderizadas: NotaMidiRender[] = [];

  // Ordena progressão por compasso
  const progOrdenada = [...input.progressao].sort((a, b) => a.compasso - b.compasso);

  for (let i = 0; i < progOrdenada.length; i++) {
    const passo = progOrdenada[i];
    const proxCompasso = (i + 1 < progOrdenada.length) ? progOrdenada[i + 1].compasso : (input.compassos_total + 1);
    const duracaoCompassos = proxCompasso - passo.compasso;

    const tempoInicio = (passo.compasso - 1) * segundosPorCompasso;
    const tempoDuracao = duracaoCompassos * segundosPorCompasso;

    const notasOriginais = resolverNotasAcorde(
      input.tonalidade,
      input.escala,
      passo.grau,
      passo.qualidade,
      camada.oitava
    );
    const notasAcorde = aplicarVoicing(notasOriginais, camada.voicing);

    const velBase = 0.75;
    const velVar = (input.humanizacao?.velocidade_variacao ?? 8) / 127;
    const timingVarSec = ((input.humanizacao?.micro_timing_ms ?? 6) / 1000);

    if (camada.papel === "acordes") {
      // Pad sustentado por todo o bloco do acorde
      for (const nota of notasAcorde) {
        const velHumanizada = Math.min(1.0, Math.max(0.2, velBase + (rng() * 2 - 1) * velVar));
        const timingOffset = (rng() * 2 - 1) * timingVarSec;
        notasRenderizadas.push({
          midi: nota,
          time: Math.max(0, tempoInicio + timingOffset),
          duration: Math.max(0.1, tempoDuracao - 0.05),
          velocity: velHumanizada
        });
      }
    } else if (camada.papel === "baixo") {
      // Padrão clássico synthwave: colcheias na fundamental
      const fundamental = notasAcorde[0];
      const stepDuration = segundosPorTempo / 2; // colcheia
      const numSteps = Math.floor(tempoDuracao / stepDuration);

      for (let s = 0; s < numSteps; s++) {
        const stepTime = tempoInicio + s * stepDuration;
        const velHumanizada = Math.min(1.0, Math.max(0.2, (s % 2 === 0 ? 0.85 : 0.7) + (rng() * 2 - 1) * velVar));
        const timingOffset = (rng() * 2 - 1) * timingVarSec;
        notasRenderizadas.push({
          midi: fundamental,
          time: Math.max(0, stepTime + timingOffset),
          duration: stepDuration * 0.85,
          velocity: velHumanizada
        });
      }
    } else if (camada.papel === "arpejo") {
      // Semicolcheias ascendentes e descendentes
      const stepDuration = segundosPorTempo / 4; // semicolcheia
      const numSteps = Math.floor(tempoDuracao / stepDuration);
      
      const poolNotas = [...notasAcorde];
      if (camada.oitavas_extra && camada.oitavas_extra > 0) {
        for (let o = 1; o <= camada.oitavas_extra; o++) {
          poolNotas.push(...notasAcorde.map((n) => n + 12 * o));
        }
      }

      for (let s = 0; s < numSteps; s++) {
        const notaIdx = s % poolNotas.length;
        const stepTime = tempoInicio + s * stepDuration;
        const velHumanizada = Math.min(1.0, Math.max(0.2, 0.7 + (rng() * 2 - 1) * velVar));
        const timingOffset = (rng() * 2 - 1) * timingVarSec;
        notasRenderizadas.push({
          midi: poolNotas[notaIdx],
          time: Math.max(0, stepTime + timingOffset),
          duration: stepDuration * 0.8,
          velocity: velHumanizada
        });
      }
    } else {
      // Melodia básica ou padrão livre
      for (const nota of notasAcorde) {
        notasRenderizadas.push({
          midi: nota,
          time: tempoInicio,
          duration: segundosPorTempo * 2,
          velocity: velBase
        });
      }
    }
  }

  return notasRenderizadas;
}

/**
 * Gera arquivos .mid prontos para o FL Studio
 */
export async function gerarArquivosMidi(
  inputRaw: unknown,
  diretorioSaida: string
): Promise<ResultadoGeracaoMidi> {
  const input = GerarMidiInputSchema.parse(inputRaw);

  if (!fs.existsSync(diretorioSaida)) {
    fs.mkdirSync(diretorioSaida, { recursive: true });
  }

  const arquivosGerados: { papel: string; canal_nome: string; caminho: string }[] = [];

  for (let idx = 0; idx < input.camadas.length; idx++) {
    const camada = input.camadas[idx];
    const notas = renderizarCamadaMidi(input, idx);

    const midi = new Midi();
    midi.header.setTempo(input.bpm);
    midi.header.timeSignatures.push({
      ticks: 0,
      timeSignature: [4, 4]
    });

    const track = midi.addTrack();
    track.name = `${camada.canal_nome}_${camada.papel}`;

    for (const n of notas) {
      track.addNote({
        midi: n.midi,
        time: n.time,
        duration: n.duration,
        velocity: n.velocity
      });
    }

    const nomeArquivo = `${camada.canal_nome.toLowerCase()}_${camada.papel}.mid`;
    const caminhoCompleto = path.join(diretorioSaida, nomeArquivo);
    fs.writeFileSync(caminhoCompleto, Buffer.from(midi.toArray()));

    arquivosGerados.push({
      papel: camada.papel,
      canal_nome: camada.canal_nome,
      caminho: caminhoCompleto
    });
  }

  return {
    arquivos: arquivosGerados,
    resumo_musical: {
      tonalidade: input.tonalidade,
      escala: input.escala,
      bpm: input.bpm,
      total_compassos: input.compassos_total,
      camadas: input.camadas.map((c) => `${c.canal_nome} (${c.papel})`)
    }
  };
}
