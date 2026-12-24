#  Assistente de IA para FL Studio 21

Agente inteligente de produção musical ao lado do FL Studio 21, especializado em **synthwave** e **ambient**, utilizando a API do Gemini e focado exclusivamente em **plugins nativos do FL Studio 21**.

## Estrutura do Projeto

```
fl-agent-music/
├─ packages/
│  ├─ shared/        # Schemas Zod, tipos TypeScript compartilhados, validações
│  ├─ midi/          # Motor determinístico de teoria musical e exportação .mid (@tonejs/midi)
│  ├─ agent/         # Cérebro do agente: Gemini SDK, loop de tools, memória e prompts
├─ bridge/
│  ├─ audio/         # Análise de áudio WAV (Python: métricas acústicas, loudness, FFT)
│  ├─ fl-script/     # Script MIDI Device do FL Studio (Python do FL para controle/automação)
├─ apps/
│  ├─ desktop/       # Janela lateral Electron + React + Vite
├─ knowledge/        # Heurísticas de mixagem, design de som, teoria e mapas de plugins
├─ tests/            # Testes unitários vitest/pytest e suíte golden
```

## Como Usar

Consulte `FL_GEMINI.md` para o roteiro arquitetural completo e especificações técnicas.
