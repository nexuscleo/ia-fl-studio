cmake_minimum_required(VERSION 3.22)

project(FLAgentMusicVST3 VERSION 0.1.0 LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include(FetchContent)

# Baixa o JUCE 8 automaticamente no configure (sem precisar instalar manualmente)
FetchContent_Declare(
    JUCE
    GIT_REPOSITORY https://github.com/juce-framework/JUCE.git
    GIT_TAG        8.0.4
    GIT_SHALLOW    TRUE
)
FetchContent_MakeAvailable(JUCE)

juce_add_plugin(FLAgentMusicVST3
    COMPANY_NAME "fl_agent_music"
    PLUGIN_MANUFACTURER_CODE Flcp
    PLUGIN_CODE Flc1
    FORMATS VST3
    PRODUCT_NAME "fl_agent_music"
    IS_SYNTH FALSE
    NEEDS_MIDI_INPUT FALSE
    NEEDS_MIDI_OUTPUT FALSE
    IS_MIDI_EFFECT FALSE
    EDITOR_WANTS_KEYBOARD_FOCUS TRUE
    COPY_PLUGIN_AFTER_BUILD FALSE
    VST3_CATEGORIES "Tools" "Analyzer"
)

target_sources(FLAgentMusicVST3
    PRIVATE
        Source/PluginProcessor.cpp
        Source/PluginProcessor.h
        Source/PluginEditor.cpp
        Source/PluginEditor.h
        Source/AgentClient.cpp
        Source/AgentClient.h
)

target_compile_definitions(FLAgentMusicVST3
    PUBLIC
        JUCE_WEB_BROWSER=0
        JUCE_USE_CURL=0
        JUCE_VST3_CAN_REPLACE_VST2=0
)

target_compile_options(FLAgentMusicVST3
    PRIVATE
        $<$<CXX_COMPILER_ID:MSVC>:/utf-8>
)

target_link_libraries(FLAgentMusicVST3
    PRIVATE
        juce::juce_audio_utils
        juce::juce_gui_basics
        juce::juce_core
        juce::juce_data_structures
    PUBLIC
        juce::juce_recommended_config_flags
        juce::juce_recommended_lto_flags
        juce::juce_recommended_warning_flags
)
