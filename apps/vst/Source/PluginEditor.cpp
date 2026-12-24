#include "PluginEditor.h"

namespace
{
    const juce::Colour kBgDark      = juce::Colour(0xff121318);
    const juce::Colour kBgPanel     = juce::Colour(0xff1a1c24);
    const juce::Colour kAccent      = juce::Colour(0xff7c5cff);
    const juce::Colour kTextPrimary = juce::Colour(0xffeceef4);
    const juce::Colour kTextMuted   = juce::Colour(0xff9aa0b2);
    const juce::Colour kStatusOk    = juce::Colour(0xff38d399);
    const juce::Colour kStatusErr   = juce::Colour(0xfff87171);
}

FLAgentMusicAudioProcessorEditor::FLAgentMusicAudioProcessorEditor(FLAgentMusicAudioProcessor& p)
    : AudioProcessorEditor(&p), audioProcessor(p)
{
    setSize(520, 680);
    setResizable(true, true);
    setResizeLimits(420, 500, 960, 1080);

    // Cabeçalho
    tituloLabel.setText("fl_agent_music VST3", juce::dontSendNotification);
    tituloLabel.setFont(juce::FontOptions(18.0f, juce::Font::bold));
    tituloLabel.setColour(juce::Label::textColourId, kTextPrimary);
    addAndMakeVisible(tituloLabel);

    statusLabel.setText("Verificando servidor...", juce::dontSendNotification);
    statusLabel.setFont(juce::FontOptions(12.5f));
    statusLabel.setJustificationType(juce::Justification::centredRight);
    statusLabel.setColour(juce::Label::textColourId, kTextMuted);
    addAndMakeVisible(statusLabel);

    // Configuração rápida (Projeto & Token)
    projetoLabel.setText("Projeto:", juce::dontSendNotification);
    projetoLabel.setColour(juce::Label::textColourId, kTextMuted);
    addAndMakeVisible(projetoLabel);

    projetoInput.setText(audioProcessor.nomeProjeto, juce::dontSendNotification);
    projetoInput.setColour(juce::TextEditor::backgroundColourId, kBgPanel);
    projetoInput.setColour(juce::TextEditor::textColourId, kTextPrimary);
    projetoInput.onTextChange = [this] {
        audioProcessor.nomeProjeto = projetoInput.getText().trim();
    };
    addAndMakeVisible(projetoInput);

    tokenLabel.setText("Token:", juce::dontSendNotification);
    tokenLabel.setColour(juce::Label::textColourId, kTextMuted);
    addAndMakeVisible(tokenLabel);

    tokenInput.setPasswordCharacter('*');
    tokenInput.setText(audioProcessor.tokenLocal, juce::dontSendNotification);
    tokenInput.setTextToShowWhenEmpty("Cole o FL_AGENT_TOKEN", kTextMuted);
    tokenInput.setColour(juce::TextEditor::backgroundColourId, kBgPanel);
    tokenInput.setColour(juce::TextEditor::textColourId, kTextPrimary);
    tokenInput.onTextChange = [this] {
        audioProcessor.tokenLocal = tokenInput.getText().trim();
    };
    addAndMakeVisible(tokenInput);

    reconectarBtn.setColour(juce::TextButton::buttonColourId, kBgPanel);
    reconectarBtn.onClick = [this] { atualizarStatusServidor(); };
    addAndMakeVisible(reconectarBtn);

    // Histórico do chat
    chatHistorico.setMultiLine(true);
    chatHistorico.setReadOnly(true);
    chatHistorico.setScrollbarsShown(true);
    chatHistorico.setCaretVisible(false);
    chatHistorico.setColour(juce::TextEditor::backgroundColourId, kBgPanel);
    chatHistorico.setColour(juce::TextEditor::textColourId, kTextPrimary);
    chatHistorico.setFont(juce::FontOptions(14.0f));
    addAndMakeVisible(chatHistorico);

    // Atalhos rápidos
    auto configurarAtalho = [this](juce::TextButton& btn, const juce::String& prompt) {
        btn.setColour(juce::TextButton::buttonColourId, kBgPanel);
        btn.onClick = [this, prompt] { enviarMensagem(prompt); };
        addAndMakeVisible(btn);
    };
    configurarAtalho(atalhoMidiBtn, "Crie uma progressao synthwave em La menor, 100 BPM para PAD, baixo e arpejo.");
    configurarAtalho(atalhoPadBtn, "Me de uma receita de pad analogico escuro no Sytrus.");
    configurarAtalho(atalhoMixBtn, "Quero analisar a mixagem atual. Quais metricas voce precisa?");

    // Entrada de mensagem
    mensagemInput.setMultiLine(false);
    mensagemInput.setReturnKeyStartsNewLine(false);
    mensagemInput.setTextToShowWhenEmpty("Pergunte sobre mixagem, MIDI ou design de som...", kTextMuted);
    mensagemInput.setColour(juce::TextEditor::backgroundColourId, kBgPanel);
    mensagemInput.setColour(juce::TextEditor::textColourId, kTextPrimary);
    mensagemInput.onReturnKey = [this] {
        enviarMensagem(mensagemInput.getText());
    };
    addAndMakeVisible(mensagemInput);

    enviarBtn.setColour(juce::TextButton::buttonColourId, kAccent);
    enviarBtn.onClick = [this] {
        enviarMensagem(mensagemInput.getText());
    };
    addAndMakeVisible(enviarBtn);

    adicionarLogChat("Sistema", "fl_agent_music VST3 pronto. Inicie o serviço local ('pnpm run server') e informe o Token.");
    atualizarStatusServidor();
}

void FLAgentMusicAudioProcessorEditor::paint(juce::Graphics& g)
{
    g.fillAll(kBgDark);
}

void FLAgentMusicAudioProcessorEditor::resized()
{
    auto area = getLocalBounds().reduced(12);

    // Linha 1: Cabeçalho
    auto header = area.removeFromTop(28);
    tituloLabel.setBounds(header.removeFromLeft(180));
    statusLabel.setBounds(header);

    area.removeFromTop(8);

    // Linha 2: Projeto + Token + Reconectar
    auto configRow = area.removeFromTop(26);
    projetoLabel.setBounds(configRow.removeFromLeft(54));
    projetoInput.setBounds(configRow.removeFromLeft(110));
    configRow.removeFromLeft(8);
    tokenLabel.setBounds(configRow.removeFromLeft(46));
    reconectarBtn.setBounds(configRow.removeFromRight(92));
    configRow.removeFromRight(6);
    tokenInput.setBounds(configRow);

    area.removeFromTop(10);

    // Rodapé: Input + Enviar
    auto inputRow = area.removeFromBottom(32);
    enviarBtn.setBounds(inputRow.removeFromRight(84));
    inputRow.removeFromRight(8);
    mensagemInput.setBounds(inputRow);

    area.removeFromBottom(8);

    // Atalhos rápidos
    auto atalhosRow = area.removeFromBottom(26);
    auto larguraBotao = (atalhosRow.getWidth() - 12) / 3;
    atalhoMidiBtn.setBounds(atalhosRow.removeFromLeft(larguraBotao));
    atalhosRow.removeFromLeft(6);
    atalhoPadBtn.setBounds(atalhosRow.removeFromLeft(larguraBotao));
    atalhosRow.removeFromLeft(6);
    atalhoMixBtn.setBounds(atalhosRow);

    area.removeFromBottom(8);

    // Área central: Chat
    chatHistorico.setBounds(area);
}

void FLAgentMusicAudioProcessorEditor::atualizarStatusServidor()
{
    statusLabel.setText("Conectando...", juce::dontSendNotification);
    statusLabel.setColour(juce::Label::textColourId, kTextMuted);

    juce::Component::SafePointer<FLAgentMusicAudioProcessorEditor> safeThis(this);
    AgentClient::verificarSaude(audioProcessor.urlServidor, [safeThis](AgentHealthResult res) {
        if (safeThis == nullptr)
            return;

        if (res.ok)
        {
            juce::String texto = res.geminiConfigurado
                ? "Online (" + res.modelo + ")"
                : "Online (Sem GEMINI_API_KEY)";
            safeThis->statusLabel.setText(texto, juce::dontSendNotification);
            safeThis->statusLabel.setColour(juce::Label::textColourId, kStatusOk);
        }
        else
        {
            safeThis->statusLabel.setText("Offline", juce::dontSendNotification);
            safeThis->statusLabel.setColour(juce::Label::textColourId, kStatusErr);
        }
    });
}

void FLAgentMusicAudioProcessorEditor::enviarMensagem(const juce::String& textoBruto)
{
    auto texto = textoBruto.trim();
    if (texto.isEmpty() || aguardandoResposta)
        return;

    if (audioProcessor.tokenLocal.isEmpty())
    {
        adicionarLogChat("Erro", "Informe o Token local exibido ao rodar 'pnpm run server'.");
        return;
    }

    aguardandoResposta = true;
    enviarBtn.setEnabled(false);
    mensagemInput.clear();
    adicionarLogChat("Você", texto);

    juce::Component::SafePointer<FLAgentMusicAudioProcessorEditor> safeThis(this);
    AgentClient::enviarChat(
        audioProcessor.urlServidor,
        audioProcessor.tokenLocal,
        audioProcessor.nomeProjeto.isNotEmpty() ? audioProcessor.nomeProjeto : "ProjetoFL",
        texto,
        historicoConversa,
        [safeThis](AgentChatResult res) {
            if (safeThis == nullptr)
                return;

            safeThis->aguardandoResposta = false;
            safeThis->enviarBtn.setEnabled(true);

            if (res.ok)
            {
                if (res.historicoAtualizado.isArray())
                    safeThis->historicoConversa = res.historicoAtualizado;
                safeThis->adicionarLogChat("fl_agent_music", res.texto);
            }
            else
            {
                safeThis->adicionarLogChat("Erro", res.erro);
            }
        });
}

void FLAgentMusicAudioProcessorEditor::adicionarLogChat(const juce::String& autor, const juce::String& texto)
{
    juce::String linha = "[" + autor + "] " + texto + "\n\n";
    chatHistorico.moveCaretToEnd();
    chatHistorico.insertTextAtCaret(linha);
}
