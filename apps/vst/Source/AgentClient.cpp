#include "CopilotClient.h"
#include <juce_events/juce_events.h>
#include <thread>

void CopilotClient::verificarSaude(
    const juce::String& baseUrl,
    std::function<void(CopilotHealthResult)> onComplete)
{
    std::thread([baseUrl, onComplete = std::move(onComplete)]() mutable {
        CopilotHealthResult resultado;

        juce::URL url(baseUrl + "/health");
        int statusCode = 0;
        auto stream = url.createInputStream(
            juce::URL::InputStreamOptions(juce::URL::ParameterHandling::inAddress)
                .withConnectionTimeoutMs(2500)
                .withStatusCode(&statusCode));

        if (stream == nullptr || statusCode != 200)
        {
            resultado.ok = false;
            resultado.erro = "Serviço local offline. Execute 'pnpm run server' na raiz do projeto.";
        }
        else
        {
            auto body = stream->readEntireStreamAsString();
            auto json = juce::JSON::parse(body);
            if (json.isObject())
            {
                resultado.ok = static_cast<bool>(json.getProperty("ok", false));
                resultado.geminiConfigurado = static_cast<bool>(json.getProperty("geminiConfigurado", false));
                resultado.modelo = json.getProperty("modelo", "desconhecido").toString();
            }
            else
            {
                resultado.ok = false;
                resultado.erro = "Resposta inválida de /health.";
            }
        }

        juce::MessageManager::callAsync([onComplete = std::move(onComplete), resultado]() {
            if (onComplete)
                onComplete(resultado);
        });
    }).detach();
}

void CopilotClient::enviarChat(
    const juce::String& baseUrl,
    const juce::String& token,
    const juce::String& nomeProjeto,
    const juce::String& mensagem,
    const juce::var& historico,
    std::function<void(CopilotChatResult)> onComplete)
{
    std::thread([baseUrl, token, nomeProjeto, mensagem, historico, onComplete = std::move(onComplete)]() mutable {
        CopilotChatResult resultado;

        auto* payloadObj = new juce::DynamicObject();
        payloadObj->setProperty("nomeProjeto", nomeProjeto);
        payloadObj->setProperty("mensagem", mensagem);
        payloadObj->setProperty("historico", historico.isArray() ? historico : juce::var(juce::Array<juce::var>()));

        juce::var payloadVar(payloadObj);
        juce::String jsonBody = juce::JSON::toString(payloadVar, true);

        juce::URL url = juce::URL(baseUrl + "/chat").withPOSTData(jsonBody);
        juce::String extraHeaders = "Content-Type: application/json\r\nX-Copilot-Token: " + token + "\r\n";

        int statusCode = 0;
        auto stream = url.createInputStream(
            juce::URL::InputStreamOptions(juce::URL::ParameterHandling::inPostData)
                .withHttpRequestCmd("POST")
                .withExtraHeaders(extraHeaders)
                .withConnectionTimeoutMs(30000)
                .withStatusCode(&statusCode));

        if (stream == nullptr)
        {
            resultado.ok = false;
            resultado.erro = "Não foi possível conectar ao serviço local (" + baseUrl + ").";
        }
        else
        {
            auto body = stream->readEntireStreamAsString();
            auto json = juce::JSON::parse(body);
            if (json.isObject())
            {
                resultado.ok = static_cast<bool>(json.getProperty("ok", false));
                if (resultado.ok)
                {
                    resultado.texto = json.getProperty("texto", "").toString();
                    resultado.historicoAtualizado = json.getProperty("historicoAtualizado", juce::var());
                }
                else
                {
                    resultado.erro = json.getProperty("erro", "Erro desconhecido (HTTP " + juce::String(statusCode) + ")").toString();
                }
            }
            else
            {
                resultado.ok = false;
                resultado.erro = "Resposta inválida do servidor (HTTP " + juce::String(statusCode) + ").";
            }
        }

        juce::MessageManager::callAsync([onComplete = std::move(onComplete), resultado]() {
            if (onComplete)
                onComplete(resultado);
        });
    }).detach();
}
