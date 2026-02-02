LibrasConnect – Sistema de Tradução Automática Português–LIBRAS em Tempo Real

Este repositório reúne os principais componentes de um sistema experimental para tradução automática de fala em Português Brasileiro para glosas em LIBRAS, com exibição por meio de um avatar tridimensional acessível via web.

O projeto foi desenvolvido com foco em acessibilidade, processamento em tempo real e integração modular, servindo como base para pesquisa acadêmica na área de Tecnologias Assistivas, Processamento de Linguagem Natural e Acessibilidade Digital.

📦 Conteúdo do Repositório

O repositório é composto por três módulos principais:

1. Tradutor Português–LIBRAS

Implementação de um tradutor baseado em modelo neural do tipo sequence-to-sequence, responsável por converter texto em Português Brasileiro para glosas estruturadas em LIBRAS.
Este módulo abstrai o carregamento do modelo, tokenização e inferência, fornecendo uma interface simples para tradução textual.

Arquivo principal:

hoitranslator.py

2. Servidor de Transcrição e Tradução em Tempo Real

Servidor assíncrono que realiza:

captura contínua de áudio via WebSocket

detecção de atividade de voz (VAD)

segmentação inteligente de fala

transcrição automática utilizando o modelo Whisper

tradução do texto transcrito para glosas em LIBRAS

O servidor foi projetado para minimizar alucinações, tratar ruídos e preservar contexto entre segmentos consecutivos de fala.

Arquivo principal:

serverWhisper.py

3. Interface Web Acessível (Frontend)

Interface web desenvolvida em HTML, CSS e JavaScript, seguindo as diretrizes da WCAG 2.1, com suporte a:

navegação por teclado

regiões ARIA e anúncios para leitores de tela

contraste adequado e redundância semântica

exibição sequencial de traduções

A interface recebe as glosas via WebSocket e as encaminha para um avatar do VLibras, responsável pela sinalização visual em LIBRAS.

Arquivo principal:

wcag_accessible_frontend.html

🎯 Objetivo do Projeto

O objetivo do LibrasConnect é investigar e demonstrar a viabilidade de um pipeline completo de tradução automática acessível, integrando:

reconhecimento automático de fala

tradução neural

tecnologias assistivas baseadas em avatar

O sistema não substitui intérpretes humanos, mas se propõe como ferramenta de apoio e pesquisa, especialmente em contextos educacionais e experimentais.

⚠️ Observações Importantes

O projeto possui caráter acadêmico e experimental

Os modelos utilizados devem ser obtidos separadamente

O desempenho depende das condições de áudio e do hardware disponível

A tradução para LIBRAS ocorre no nível de glosas, não de sinais gramaticalmente completos

📚 Contexto Acadêmico

Este repositório acompanha uma dissertação acadêmica e os códigos apresentados correspondem aos apêndices técnicos do trabalho, organizados de forma a garantir reprodutibilidade, clareza metodológica e conformidade com boas práticas de acessibilidade.