# VoiceTyper — Teclado por Voz Offline para Windows

Digitador por voz global offline para **Windows 10/11**. Fale no microfone e o texto aparece onde o cursor estiver — WhatsApp Web, navegadores, editores, formularios, qualquer campo de texto.

Usa o modelo [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) rodando **100% local** na sua maquina. Nenhum audio sai do seu computador.

---

## Recursos

- **100% Offline** — Privacidade total, sem envio de dados para servidores
- **Aceleracao GPU (CUDA)** — Transcricao instantanea com placas NVIDIA (detecta automaticamente)
- **Fallback CPU** — Funciona sem GPU (mais lento, modelo `small` recomendado)
- **Painel de Controle Visual** — Dashboard moderno com botao de microfone, VU meter em tempo real e historico
- **Dois modos de gravacao:**
  - **Toggle** (`Ctrl+Alt+Shift`): pressione para iniciar, pressione de novo para parar
  - **Push-to-Talk** (`Ctrl+Alt+Space`): segure para gravar, solte para transcrever
- **Deteccao automatica de silencio** — Para a gravacao quando voce para de falar
- **Bandeja do sistema** — Roda minimizado com icone na system tray
- **Onboarding guiado** — Assistente de configuracao no primeiro uso (teste de mic + download do modelo)
- **Configuracoes visuais** — Idioma, modelo, atalhos, sensibilidade, startup com Windows
- **Suporte a consoles** — Detecta CMD/PowerShell e digita caractere por caractere automaticamente

---

## Requisitos

- Windows 10 ou 11
- Python 3.11+ (testado com Python 3.14)
- Microfone
- **(Recomendado)** GPU NVIDIA com CUDA para modelos `medium` e `large-v3`

---

## Instalacao

```bash
# 1. Clone o repositorio
git clone https://github.com/SEU_USUARIO/voicetyper.git
cd voicetyper

# 2. Crie o ambiente virtual
python -m venv venv

# 3. Ative o ambiente
venv\Scripts\activate

# 4. Instale as dependencias
pip install -r requirements.txt

# 5. Execute
pythonw main.py
```

No primeiro uso, o assistente de configuracao vai:
1. Testar seu microfone
2. Baixar o modelo Whisper (`small`, ~460MB, apenas uma vez)
3. Mostrar os atalhos de teclado

---

## Modelos Whisper Disponiveis

| Modelo    | Tamanho | Velocidade   | Precisao | Recomendacao           |
|-----------|---------|--------------|----------|------------------------|
| tiny      | ~75MB   | Muito rapido | Baixa    | Testes rapidos          |
| base      | ~140MB  | Rapido       | Razoavel | Uso casual em CPU       |
| small     | ~460MB  | Equilibrado  | Boa      | **Recomendado (CPU)**   |
| medium    | ~1.5GB  | Moderado     | Alta     | **Recomendado (GPU)**   |
| large-v3  | ~3GB    | Lento        | Maxima   | GPU dedicada com CUDA   |

Troque o modelo em **Configuracoes** no painel ou na bandeja do sistema.

---

## Estrutura do Projeto

```
voicetyper/
├── main.py                    # Ponto de entrada e orquestrador
├── requirements.txt           # Dependencias Python
├── modules/
│   ├── audio_capture.py       # Captura de audio via sounddevice
│   ├── whisper_engine.py      # Motor Whisper (download, carga, transcricao)
│   ├── text_injector.py       # Injeta texto no campo ativo via clipboard
│   ├── hotkey_manager.py      # Atalhos globais de teclado
│   ├── control_panel.py       # Dashboard visual (Tkinter)
│   ├── settings_panel.py      # Painel de configuracoes
│   ├── onboarding.py          # Assistente de primeiro uso
│   ├── tray_icon.py           # Icone na bandeja do sistema (pystray)
│   └── notification.py        # Notificacoes toast nativas do Windows
└── README.md
```

## Configuracao

As configuracoes ficam em `~/.voicetyper/config.json` e incluem:

- **Idioma**: `pt` (portugues) ou `en` (ingles)
- **Modelo Whisper**: tiny, base, small, medium, large-v3
- **Atalhos de teclado**: personalizaveis
- **Limiar de silencio**: sensibilidade da deteccao de pausa (RMS)
- **Duracao do silencio**: tempo de pausa para auto-stop
- **Iniciar com Windows**: registro automatico no startup

Os modelos Whisper sao armazenados em `~/.voicetyper/models/` e os logs em `~/.voicetyper/logs/`.

---

## Notas Tecnicas

- Compativel com **Python 3.14** (thread-safety do Tkinter via queue polling)
- Deteccao inteligente de CUDA: usa GPU automaticamente quando disponivel, senao usa CPU/int8
- Tratamento global de excecoes com log persistente e notificacao toast
- Arquitetura modular com responsabilidade unica por modulo

## Licenca

MIT License
