# CDPR-SCAN — Cisco Discovery Protocol Reporter
## MonkeyMental Development Group | v2.4.0
**Desenvolvido e mantido por Marcos Aosf — Versão Windows CLI & Interactive**

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://python.org)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-brightgreen.svg)]()
[![License](https://img.shields.io/badge/License-MIT-orange.svg)]()

O **CDPR-SCAN** é um utilitário avançado para terminal que identifica rapidamente em qual **switch, porta e VLAN** o seu dispositivo está fisicamente conectado, capturando e decodificando pacotes **CDP** (Cisco Discovery Protocol) e **LLDP** (802.1AB) diretamente na placa de rede.

---

## 🚀 Novidades & Funcionalidades da Versão Atual

- **Execução Automática com Duplo-Clique (`cdpr.bat`)**:
  - **Elevação Automática (UAC)**: Solicita permissões de Administrador automaticamente se necessário (essencial para captura raw com Npcap/Scapy).
  - **Modo Interativo Automático (`-i`)**: Ao abrir com duplo clique sem parâmetros, lista as interfaces e permite escolher a porta pelo teclado.
  - **Uso como CLI**: Suporta passagem direta de parâmetros no prompt (ex: `cdpr.bat -d Ethernet -v`).
- **Captura Híbrida Inteligente**: Captura pacotes reais via Scapy/Npcap ou faz fallback transparente para simulação demonstrativa se não houver driver de captura instalado.
- **Interface Terminal Rica**: Construída com a biblioteca `rich`, incluindo tabelas coloridas, progresso visual e suporte nativo a UTF-8 no Windows.
- **Relatórios & Exportação**: Suporte a exportação dos dados dos vizinhos em formato JSON (`-e`) ou envio via HTTP POST para servidores REST/SOC (`-r`).

---

## ⚡ Como Rodar o Projeto

### Método 1: Duplo-Clique Rápido (Recomendado no Windows)
Basta dar **duplo clique no arquivo `cdpr.bat`**:
1. O script solicitará elevação de Administrador (UAC) caso não esteja elevado.
2. O modo interativo (`-i`) será iniciado automaticamente, listando suas placas de rede (Ethernet, Wi-Fi, etc.).
3. Digite o número da interface desejada e pressione Enter.
4. O programa escutará os anúncios do switch e exibirá os dados formatados na tela.

---

### Método 2: Via Linha de Comando (Prompt / PowerShell / Terminal)
Abra o prompt no diretório do projeto e utilize:

```bat
:: Modo interativo (menu de seleção)
cdpr.bat

:: Captura direta na placa cabeada (Ethernet)
cdpr.bat -d Ethernet

:: Modo detalhado (exibe todos os TLVs, modelo do switch, IP, software IOS e VLAN nativa)
cdpr.bat -d Ethernet -v

:: Modo contínuo (não encerra no primeiro pacote) com timeout de 120 segundos
cdpr.bat -d Ethernet -v -c -t 120

:: Modo simulação (demonstração sem necessidade de switch físico ou Npcap)
cdpr.bat --demo -v -c

:: Listar apenas as placas de rede identificadas
cdpr.bat -l
```

*(Se estiver executando diretamente com Python: `py cdpr.py -d Ethernet -v`)*

---

## 📥 Instalação & Pré-requisitos

### Pré-requisitos:
1. **Python 3.8+** instalado (certifique-se de marcar a opção *"Add Python to PATH"* durante a instalação).
2. **Npcap** instalado no Windows (obrigatório para captura real de pacotes Ethernet camada 2).

### Instalação Automatizada (Windows):
1. **Instalação Geral**: Execute `install.bat`.
   - Detecta o Python.
   - Baixa e instala o Npcap 1.88 automaticamente.
   - Instala as dependências pip (`requirements.txt`).
2. **Instalar Apenas o Npcap**: Caso já tenha o Python e as dependências, execute `instalar_npcap.bat` (ou `instalar_npcap.ps1`).

### Instalação Manual via Pip:
```bash
pip install -r requirements.txt
```
*Dependências instaladas:*
- `rich>=13.0.0` (Interface e tabelas visuais no terminal)
- `scapy>=2.5.0` (Captura e dissecação de pacotes L2)
- `netifaces-plus>=0.11.0` (Detecção de placas de rede e endereçamento)
- `requests>=2.28.0` (Envio opcional de telemetria a servidores externos)

---

## 🛠️ Opções do Comando (CLI Flags)

| Parâmetro | Descrição |
|---|---|
| `-i` | **Modo Interativo** — exibe menu para escolher a placa de rede |
| `-d <IFACE>` | Define a interface de rede manualmente (ex: `Ethernet`, `Wi-Fi`) |
| `-l` | Lista as placas de rede disponíveis com seus respectivos IPs e MACs |
| `-v` | **Verbose** — decodifica e exibe todos os TLVs CDP conhecidos |
| `-vv` | **Extra Verbose** — inclui TLVs proprietários e desconhecidos |
| `-c` | **Contínuo** — mantém a escuta ativa em tempo real (até Ctrl+C) |
| `-q` | **Silencioso / Machine-readable** — formato limpo `hostname:porta` |
| `-o` | Filtra e escuta **apenas CDP** (Cisco Discovery Protocol) |
| `-a` | Filtra e escuta **apenas LLDP** (IEEE 802.1AB) |
| `-t <SEG>` | Tempo limite de escuta em segundos (padrão: 60) |
| `-n <QTD>` | Interrompe após capturar N pacotes |
| `-e <ARQ>` | Exporta o resultado da captura em formato JSON |
| `-r <URL>` | Envia relatório via HTTP POST para endpoint REST |
| `--demo` | Ativa ambiente de simulação com equipamentos Cisco virtuais |
| `-h`, `--help` | Exibe a tela de ajuda completa |

---

## 📋 Informações Decodificadas pelo Scanner

Quando executado no modo verbose (`-v`), o **CDPR-SCAN** extrai e organiza:
- 🏷️ **Device ID / Hostname** do switch
- 🌐 **Endereço IPv4 / IPv6 de Gerenciamento**
- 🔌 **Port ID** (ex: `GigabitEthernet1/0/24`, `TenGigabitEthernet0/1`)
- ⚙️ **Capacidades do Equipamento** (Router, Switch, Bridge, VoIP, etc.)
- 💻 **Plataforma / Modelo de Hardware** (ex: `Cisco Catalyst WS-C2960X-48FPS-L`)
- 📦 **Versão do Software Cisco IOS**
- 🏷️ **VLAN Nativa** e domínio VTP
- ⚡ **Consumo de Energia PoE** (em mW) e tamanho de MTU
- 🔄 **Modo Duplex** (Full Duplex / Half Duplex)

---

## 📂 Estrutura de Arquivos

```text
CDPR-SCAN/
├── cdpr.bat            # Launcher automático Windows com elevação UAC e modo interativo
├── cdpr.py             # Script principal com engine de captura L2 e renderizador Rich
├── install.bat         # Instalador completo (Python + Npcap + bibliotecas)
├── instalar_npcap.bat  # Atalho para instalação assistida do Npcap
├── instalar_npcap.ps1  # Script PowerShell de download e setup do Npcap 1.88
├── requirements.txt    # Dependências Python (rich, scapy, netifaces-plus, requests)
└── README.md           # Documentação técnica do projeto
```

---

## 💡 Dicas de Troubleshooting

> **Acesso Negado / Permissão de Rede:**
> A captura de pacotes em camada 2 via Npcap requer privilégios elevados. O `cdpr.bat` já gerencia isso automaticamente solicitando elevação de Administrador.

> **Intervalo de Anúncios CDP:**
> Por padrão em redes Cisco, os pacotes CDP são transmitidos a cada **60 segundos**. Caso a tela aguarde pacotes, aguarde até 1 minuto ou utilize o modo contínuo com timeout ampliado:
> ```bat
> cdpr.bat -d Ethernet -c -t 120
> ```

---

## 👤 Autor

**Marcos Aosf**  
- GitHub: [@MarcosAosf](https://github.com/MarcosAosf)  
- Portfólio: [cyberaosf](https://marcosaosf.github.io/cyberaosf/)  
- Projeto desenvolvido pelo grupo de desenvolvimento **MonkeyMental**.
