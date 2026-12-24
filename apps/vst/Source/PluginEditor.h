#pragma once

#include <juce_audio_processors/juce_audio_processors.h>
#include <juce_gui_basics/juce_gui_basics.h>
#include "PluginProcessor.h"
#include "AgentClient.h"

class FLAgentMusicAudioProcessorEditor : public juce::AudioProcessorEditor
{
public:
    explicit FLAgentMusicAudioProcessorEditor(FLAgentMusicAudioProcessor&);
    ~FLAgentMusicAudioProcessorEditor() override = default;

    void paint(juce::Graphics&) override;
    void resized() override;

private:
    void atualizarStatusServidor();
    void enviarMensagem(const juce::String& texto);
    void adicionarLogChat(const juce::String& autor, const juce::String& texto);

    FLAgentMusicAudioProcessor& audioProcessor;

    juce::Label tituloLabel;
    juce::Label statusLabel;

    juce::Label projetoLabel;
    juce::TextEditor projetoInput;

    juce::Label tokenLabel;
    juce::TextEditor tokenInput;

    juce::TextButton reconectarBtn { "Reconectar" };

    juce::TextEditor chatHistorico;
    juce::TextEditor mensagemInput;
    juce::TextButton enviarBtn { "Enviar" };

    juce::TextButton atalhoMidiBtn { "Progressão Synthwave" };
    juce::TextButton atalhoPadBtn { "Pad Sytrus" };
    juce::TextButton atalhoMixBtn { "Checar Mix" };

    juce::var historicoConversa;
    bool aguardandoResposta = false;

    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(FLAgentMusicAudioProcessorEditor)
};
