# CDPR-SCAN — Cisco Discovery Protocol Reporter
## Inspirado no MonkeyMental CDPR | Versão Windows CLI & Interactive
**Desenvolvido e mantido por Marcos Aosf**

<p align="center">
  <img src="docs/banner.jpg" alt="CDPR-SCAN Preview Banner" width="100%">
</p>

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://python.org)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-brightgreen.svg)]()
[![License](https://img.shields.io/badge/License-MIT-orange.svg)]()

O **CDPR-SCAN** é um utilitário avançado para terminal inspirado no clássico **CDPR do MonkeyMental Development Group**, reimplementado e modernizado em Python + Scapy com interface visual rica em terminal. Ele identifica rapidamente em qual **switch, porta e VLAN** a sua máquina está conectada, capturando e decodificando pacotes **CDP** (Cisco Discovery Protocol) e **LLDP** (802.1AB) em tempo real.

---

## ⚡ Como Rodar o Projeto (Muito Simples!)

Para instalar as dependências e rodar o projeto, basta seguir os 3 passos abaixo:

<p align="center">
  <img src="docs/files.png" alt="Arquivos de Execução do CDPR-SCAN" width="60%">
</p>

1. **Passo 1 — Instalar Dependências Python**:  
   Dê um duplo clique no arquivo **`install.bat`**  
   *(Ele verifica o Python e instala automaticamente todas as bibliotecas necessárias do `requirements.txt`)*.

2. **Passo 2 — Instalar Driver de Captura (Npcap)**:  
   Dê um duplo clique no arquivo **`instalar_npcap.bat`**  
   *(Necessário para que o Windows consiga capturar pacotes de rede camada 2 em modo promíscuo)*.

3. **Passo 3 — Executar o CDPR**:  
   Dê um duplo clique no arquivo **`cdpr.bat`**  
   *(O script solicita elevação de Administrador automaticamente para ter acesso à placa de rede e abre o menu interativo `-i` para você escolher a interface)*.

---

## 💻 Uso via Linha de Comando (Opcional)

Se preferir utilizar pelo prompt de comando (CMD / PowerShell):

```bat
:: Modo interativo (menu de seleção de interfaces)
cdpr.bat

:: Captura direta na placa cabeada (Ethernet)
cdpr.bat -d Ethernet

:: Modo detalhado (exibe todos os TLVs, modelo do switch, IP, software IOS e VLAN)
cdpr.bat -d Ethernet -v

:: Modo contínuo (mantém escuta ativa até Ctrl+C) com timeout de 120s
cdpr.bat -d Ethernet -v -c -t 120

:: Modo simulação (demonstração sem necessidade de switch físico ou Npcap)
cdpr.bat --demo -v -c

:: Listar placas de rede disponíveis
cdpr.bat -l
```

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
├── docs/               # Imagens de documentação e apresentação
│   ├── banner.jpg      # Banner de apresentação do projeto
│   └── files.png       # Prévia dos executáveis rápidos
├── cdpr.bat            # Launcher com elevação automática (UAC) e menu interativo
├── cdpr.py             # Script principal em Python + Scapy + Rich
├── install.bat         # Instalador das dependências Python (requirements.txt)
├── instalar_npcap.bat  # Instalador automatizado do driver Npcap
├── instalar_npcap.ps1  # Script PowerShell de download e setup do Npcap
├── requirements.txt    # Bibliotecas Python (rich, scapy, netifaces-plus, requests)
└── README.md           # Documentação técnica do projeto
```

---

## 💡 Dicas de Troubleshooting

> **Acesso de Administrador:**
> A captura de pacotes em camada 2 via Npcap requer privilégios elevados. O `cdpr.bat` já gerencia isso automaticamente solicitando elevação de Administrador via UAC.

> **Tempo de Anúncio CDP:**
> Em switches Cisco, os pacotes CDP são anunciados periodicamente a cada **60 segundos**. Caso a tela aguarde pacotes, aguarde até 1 minuto ou utilize o modo contínuo com timeout ampliado:
> ```bat
> cdpr.bat -d Ethernet -c -t 120
> ```

---

## 👤 Créditos & Autoria

- **Autor e Desenvolvedor:** [Marcos Aosf](https://github.com/MarcosAosf)  
- **Inspiração:** Utilitário original CDPR por *MonkeyMental Development Group*  
- **Portfólio:** [cyberaosf](https://marcosaosf.github.io/cyberaosf/)
