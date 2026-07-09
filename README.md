# CDPR — Cisco Discovery Protocol Reporter
## MonkeyMental Development Group | v2.4.0
**Feito por Marcos Aosf — Versao 1.0 cdpr Windows**

CDPR é um aplicativo de terminal que informa em qual **switch e porta** seu dispositivo está conectado, escutando pacotes do Protocolo de Descoberta Cisco (CDP) e LLDP 802.1AB na sua interface de rede.

---

## O que é o CDPR?

O CDPR (Cisco Discovery Protocol Reporter) é uma ferramenta usada por administradores de rede e equipes de operações para identificar rapidamente a qual switch e porta um dispositivo está fisicamente conectado.

**Equivalente ao comando Ubuntu:**
```bash
sudo cdpr -d enp0s25
```
**No Windows com este programa:**
```
cdpr -d Ethernet
```

---

## Instalacao

### Windows (recomendado)

**Passo 1** — Instale o Python 3 em [https://python.org/downloads](https://python.org/downloads)
> Marque a opcao **"Add Python to PATH"** durante a instalacao

**Passo 2** — Clique duas vezes em `install.bat`
> O instalador faz tudo automaticamente:
> - Detecta o Python instalado
> - Baixa e instala o **Npcap 1.88** (necessario para captura real)
> - Instala todos os pacotes Python
> - Cria o launcher `cdpr.bat`

**Passo 3 (opcional)** — Instalar Npcap separadamente:
> Clique duas vezes em `instalar_npcap.bat`

### Manual (qualquer sistema)
```bash
py -m pip install rich scapy netifaces-plus requests
```

Para **captura real de pacotes no Windows**, instale o [Npcap](https://npcap.com).
No **Linux**, execute com `sudo` ou configure as capabilities do binario.

---

## Uso

```
cdpr [OPCOES]
```

### Opcoes disponiveis

| Opcao | Descricao |
|-------|-----------|
| `-h` | Exibir ajuda completa |
| `-l` | Listar todas as interfaces de rede disponiveis |
| `-i` | Interativo — selecionar interface pelo menu |
| `-d INTERFACE` | Especificar interface (ex: `Ethernet`, `Wi-Fi`, `eth0`) |
| `-v` | Verbose — decodifica todos os TLVs CDP conhecidos |
| `-vv` | Extra verbose — TLVs conhecidos e desconhecidos |
| `-q` | Silencioso — saida legivel por maquina (`switch:porta`) |
| `-c` | Continuo — nao para apos o primeiro pacote |
| `-s` | Silent — suprime o pacote de trigger inicial |
| `-o` | Somente CDP |
| `-a` | Somente LLDP 802.1AB |
| `-t SEGUNDOS` | Timeout em segundos (padrao: 60) |
| `-n N` | Parar apos N pacotes recebidos |
| `-r URL` | Enviar dados a um servidor (HTTP POST JSON) |
| `-u USUARIO` | Usuario para autenticacao no servidor |
| `-p SENHA` | Senha para autenticacao no servidor |
| `-e ARQUIVO` | Exportar dados capturados para arquivo JSON |
| `--demo` | Modo demo/simulacao (sem Npcap necessario) |
| `--version` | Exibir versao |

---

## Exemplos de uso

```bash
# Listar interfaces de rede
cdpr -l

# Comando principal — ver em qual switch e porta este dispositivo esta
cdpr -d Ethernet

# Verbose — exibir todos os campos CDP decodificados
cdpr -d Ethernet -v

# Extra verbose com captura continua por 2 minutos
cdpr -d Ethernet -vv -c -t 120

# Captura continua ate pressionar Ctrl+C
cdpr -d Ethernet -c

# Somente LLDP
cdpr -d Ethernet -a

# Somente CDP
cdpr -d Ethernet -o

# Saida compacta legivel por maquina (switch:porta)
cdpr -d Ethernet -q

# Reportar dados a um servidor
cdpr -d Ethernet -c -r http://meuservidor/api/cdpr

# Exportar resultados para JSON
cdpr -d Ethernet -v -e resultados.json

# Modo demo sem hardware (sem Npcap necessario)
cdpr --demo -v -c -t 30

# Selecao interativa de interface
cdpr -i -v -c
```

---

## Equivalencias Linux / Windows

| Linux / Ubuntu | Windows |
|---|---|
| `sudo cdpr -d enp0s25` | `cdpr -d Ethernet` |
| `sudo cdpr -d enp0s25 -v` | `cdpr -d Ethernet -v` |
| `sudo cdpr -d enp0s25 -vv` | `cdpr -d Ethernet -vv` |
| `sudo cdpr -d enp0s25 -c` | `cdpr -d Ethernet -c` |
| `sudo cdpr -d enp0s25 -a` | `cdpr -d Ethernet -a` |

---

## Campos CDP decodificados (modo verbose)

- Device ID (identificador do dispositivo)
- Endereco IP
- Port ID (porta do switch)
- Capacidades (Router, Switch, Host, VoIP Phone, etc.)
- Versao do Software
- Plataforma / Modelo
- VLAN Nativa
- Duplex (Full / Half)
- Dominio VTP
- MTU
- Consumo de Energia (PoE)
- Endereco de Gerenciamento
- Nome do Sistema

---

## Requisitos

| Componente | Obrigatorio | Funcao |
|---|---|---|
| Python 3.8+ | Sim | Executar o aplicativo |
| `rich` | Sim | Interface visual do terminal |
| `scapy` | Para captura real | Captura de pacotes de rede |
| `netifaces-plus` | Recomendado | Detectar interfaces e IPs |
| `requests` | Opcional | Enviar dados a servidor |
| Npcap (Windows) | Para captura real | Acesso a camada Ethernet |
| sudo / setcap (Linux) | Para captura real | Permissao para captura raw |

---

## Arquivos do projeto

| Arquivo | Descricao |
|---|---|
| `cdpr.py` | Aplicativo principal |
| `cdpr.bat` | Launcher — executa `cdpr` no terminal |
| `install.bat` | Instalador completo (Python + Npcap + pacotes) |
| `instalar_npcap.bat` | Instala somente o Npcap |
| `instalar_npcap.ps1` | Script PowerShell de download do Npcap |
| `requirements.txt` | Lista de dependencias pip |
| `README.md` | Esta documentacao |

---

## Dicas importantes

> **Captura real requer privilegios elevados.**
> Abra o CMD como **Administrador** (botao direito → "Executar como administrador") para que o Npcap consiga acessar a placa de rede.

> **CDP anuncia a cada 60 segundos.**
> Se nao receber pacotes em 30s, aguarde mais ou use `-c` (continuo) com timeout maior: `cdpr -d Ethernet -c -t 120`

> **Nao ha switch Cisco na rede?**
> Use o modo demo para testar o programa: `cdpr --demo -v -c`

---

## Sobre o MonkeyMental

O MonkeyMental é um grupo de desenvolvimento dedicado a facilitar a vida de administradores de sistemas, equipes de operacoes e engenheiros de redes. Desenvolvemos utilitários em nosso proprio tempo livre.

Se voce achar este software util e quiser apoiar os custos de desenvolvimento e hospedagem, considere fazer uma doacao.

---

*CDPR — Feito por Marcos Aosf | MonkeyMental Development Group | Versao 1.0 cdpr Windows*
