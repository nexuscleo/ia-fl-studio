#pragma once

#include <juce_core/juce_core.h>
#include <functional>

struct AgentHealthResult
{
    bool ok = false;
    bool geminiConfigurado = false;
    juce::String modelo;
    juce::String erro;
};

struct AgentChatResult
{
    bool ok = false;
    juce::String texto;
    juce::String erro;
    juce::var historicoAtualizado;
};

/**
 * Cliente HTTP assíncrono para o serviço local do fl_agent_music (127.0.0.1).
 * Todas as chamadas rodam em thread separada e retornam na Message Thread via callAsync.
 */
class AgentClient
{
public:
    static void verificarSaude(
        const juce::String& baseUrl,
        std::function<void(AgentHealthResult)> onComplete);

    static void enviarChat(
        const juce::String& baseUrl,
        const juce::String& token,
        const juce::String& nomeProjeto,
        const juce::String& mensagem,
        const juce::var& historico,
        std::function<void(AgentChatResult)> onComplete);
};
