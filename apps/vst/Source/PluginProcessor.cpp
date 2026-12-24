#include "PluginProcessor.h"
#include "PluginEditor.h"

FLAgentMusicAudioProcessor::FLAgentMusicAudioProcessor()
    : AudioProcessor(BusesProperties()
                         .withInput("Input", juce::AudioChannelSet::stereo(), true)
                         .withOutput("Output", juce::AudioChannelSet::stereo(), true))
{
}

void FLAgentMusicAudioProcessor::prepareToPlay(double, int)
{
}

void FLAgentMusicAudioProcessor::releaseResources()
{
}

bool FLAgentMusicAudioProcessor::isBusesLayoutSupported(const BusesLayout& layouts) const
{
    if (layouts.getMainOutputChannelSet() != juce::AudioChannelSet::mono()
        && layouts.getMainOutputChannelSet() != juce::AudioChannelSet::stereo())
        return false;

    if (layouts.getMainOutputChannelSet() != layouts.getMainInputChannelSet())
        return false;

    return true;
}

void FLAgentMusicAudioProcessor::processBlock(juce::AudioBuffer<float>& buffer, juce::MidiBuffer&)
{
    // Pass-through puro: NUNCA alocar memória, travar mutex ou fazer rede na thread de áudio.
    juce::ScopedNoDenormals noDenormals;
    auto totalNumInputChannels = getTotalNumInputChannels();
    auto totalNumOutputChannels = getTotalNumOutputChannels();

    for (auto i = totalNumInputChannels; i < totalNumOutputChannels; ++i)
        buffer.clear(i, 0, buffer.getNumSamples());
}

juce::AudioProcessorEditor* FLAgentMusicAudioProcessor::createEditor()
{
    return new FLAgentMusicAudioProcessorEditor(*this);
}

void FLAgentMusicAudioProcessor::getStateInformation(juce::MemoryBlock& destData)
{
    juce::ValueTree state("FLAgentMusicState");
    state.setProperty("nomeProjeto", nomeProjeto, nullptr);
    state.setProperty("urlServidor", urlServidor, nullptr);
    // Token local NÃO é salvo no .flp por segurança
    std::unique_ptr<juce::XmlElement> xml(state.createXml());
    copyXmlToBinary(*xml, destData);
}

void FLAgentMusicAudioProcessor::setStateInformation(const void* data, int sizeInBytes)
{
    std::unique_ptr<juce::XmlElement> xmlState(getXmlFromBinary(data, sizeInBytes));
    if (xmlState != nullptr && xmlState->hasTagName("FLAgentMusicState"))
    {
        auto state = juce::ValueTree::fromXml(*xmlState);
        nomeProjeto = state.getProperty("nomeProjeto", "ProjetoFL").toString();
        urlServidor = state.getProperty("urlServidor", "http://127.0.0.1:47832").toString();
    }
}

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter()
{
    return new FLAgentMusicAudioProcessor();
}
