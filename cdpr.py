#!/usr/bin/env python3
"""
CDPR - Cisco Discovery Protocol Reporter
MonkeyMental Development Group
Version 2.4.0
Feito por Marcos Aosf — Versao 1.0 cdpr Windows

Replicates the full CDPR CLI experience in a rich terminal interface.
Supports real CDP/LLDP packet capture (requires Npcap + Scapy) with
automatic fallback to demonstration mode.

Primary command (same as Linux: sudo cdpr -d enp0s25):
  cdpr -d Ethernet        -- shows which switch/port this device is on
"""

import sys
import os
import time
import argparse
import threading
import signal
import socket
import json
import random
import struct
import subprocess
from datetime import datetime

# ---------------------------------------------------------------------------
# Dependency check — rich is mandatory
# ---------------------------------------------------------------------------
try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
    from rich.prompt import Prompt
    from rich import box
    from rich.rule import Rule
except ImportError:
    print("[ERROR] 'rich' library not found.")
    print("        Run: py -m pip install rich")
    sys.exit(1)

# Force UTF-8 output on Windows to avoid cp1252 encoding errors
if sys.platform == "win32":
    try:
        # Set stdout/stderr to UTF-8 mode (Python 3.7+)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

try:
    import netifaces
    NETIFACES_AVAILABLE = True
except ImportError:
    try:
        import netifaces_plus as netifaces   # pre-built wheel alternative
        NETIFACES_AVAILABLE = True
    except ImportError:
        NETIFACES_AVAILABLE = False

try:
    from scapy.all import sniff, get_if_list
    SCAPY_AVAILABLE = True
except ImportError:
    SCAPY_AVAILABLE = False

try:
    import requests as _requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Globals
# ---------------------------------------------------------------------------
# Create console - use safe fallback on Windows if legacy renderer fails
try:
    import os
    _stdout_enc = getattr(sys.stdout, 'encoding', 'utf-8') or 'utf-8'
    if sys.platform == "win32" and os.environ.get('TERM_PROGRAM') is None:
        import io as _io
        _utf8_file = _io.TextIOWrapper(
            sys.__stdout__.buffer if hasattr(sys.__stdout__, 'buffer') else sys.__stdout__,
            encoding='utf-8', errors='replace', line_buffering=True
        )
        console = Console(file=_utf8_file, highlight=True)
    else:
        console = Console()
except Exception:
    console = Console()
neighbors: dict = {}
capture_running = False
capture_lock = threading.Lock()
packets_received = 0

VERSION = "2.4.0"
BANNER = r"""
  ___  ___  ___  ___
 / __||   \| _ \| _ \
 \__ \| |) |  _/|   /
 |___/|___/|_|  |_|_\
"""

# ---------------------------------------------------------------------------
# CDP / LLDP constants
# ---------------------------------------------------------------------------
CDP_MULTICAST  = "01:00:0c:cc:cc:cc"
LLDP_MULTICAST = "01:80:c2:00:00:0e"

CDP_CAPABILITIES = {
    0x0001: "Router",
    0x0002: "Trans-Bridge",
    0x0004: "Source-Route Bridge",
    0x0008: "Switch",
    0x0010: "Host",
    0x0020: "IGMP capable",
    0x0040: "Repeater",
    0x0080: "VoIP Phone",
    0x0100: "Remotely Managed Device",
}

# ---------------------------------------------------------------------------
# Demo data
# ---------------------------------------------------------------------------
_PLATFORMS = [
    "cisco WS-C2960-48TT-L", "cisco WS-C3750X-48P-S", "cisco WS-C4507R+E",
    "cisco WS-C6509-E",       "cisco N5K-C5010P-BF",   "cisco ASR1001-X",
    "cisco ISR4321/K9",       "cisco WS-C2960S-24PS-L","cisco N9K-C9372PX",
    "cisco WS-C3850-48P",     "cisco WS-C4948E",
]
_SOFTWARE = [
    "Cisco IOS Software, Version 15.2(2)E7, RELEASE SOFTWARE (fc4)",
    "Cisco IOS Software, Version 12.2(55)SE12, RELEASE SOFTWARE (fc2)",
    "Cisco IOS-XE Software, Version 16.9.4, RELEASE SOFTWARE (fc2)",
    "Cisco NX-OS Software, Version 7.0(3)I7(5a)",
    "Cisco IOS Software, Version 15.4(3)M6, RELEASE SOFTWARE (fc2)",
]
_VLANS      = [1, 10, 20, 100, 110, 200, 300, 999]
_DUPLEX     = ["full", "full", "half"]
_SW_PORTS   = [
    "GigabitEthernet0/1",   "GigabitEthernet0/2",  "GigabitEthernet1/0/1",
    "FastEthernet0/1",      "GigabitEthernet1/0/24","GigabitEthernet2/0/1",
    "TenGigabitEthernet1/1","GigabitEthernet0/0/0",
]
_HOSTNAMES  = [
    "sw-core-01.local",       "sw-access-floor2.corp", "dist-sw-bldgA.net",
    "access-sw-lab01",        "core-rtr-dc01.internal","edge-sw-dmz",
    "voip-sw-3rdfloor",       "mgmt-sw-rack12",
]

def _rand_mac():
    return ":".join(f"{random.randint(0,255):02x}" for _ in range(6))

def _rand_ip():
    return f"10.{random.randint(0,255)}.{random.randint(0,10)}.{random.randint(1,254)}"

def generate_demo_neighbor(iface: str, protocol: str = "CDP") -> dict:
    """Generate a realistic simulated CDP/LLDP neighbor."""
    ip = _rand_ip()
    return {
        "mac":             _rand_mac(),
        "hostname":        random.choice(_HOSTNAMES),
        "ip":              ip,
        "platform":        random.choice(_PLATFORMS),
        "local_port":      iface,
        "remote_port":     random.choice(_SW_PORTS),
        "capabilities":    [n for b, n in CDP_CAPABILITIES.items()
                            if random.choice([0x0008, 0x0001, 0x0009, 0x0028, 0x0010]) & b],
        "capabilities_raw": random.choice([0x0008, 0x0001, 0x0009]),
        "software":        random.choice(_SOFTWARE),
        "vtp_domain":      random.choice(["CORP", "LAB", "MGMT", "", "DATACENTER"]),
        "native_vlan":     random.choice(_VLANS),
        "duplex":          random.choice(_DUPLEX),
        "power_mw":        random.choice([0, 4000, 7000, 15400, 30000]),
        "mtu":             random.choice([1500, 9000]),
        "protocol":        protocol,
        "cdp_version":     2,
        "holdtime":        180,
        "iface":           iface,
        "timestamp":       datetime.now().isoformat(),
        "ttl":             random.randint(120, 180),
        "mgmt_addr":       ip,
        "system_name":     random.choice(_HOSTNAMES),
    }

# ---------------------------------------------------------------------------
# CDP raw packet decoder
# ---------------------------------------------------------------------------
def decode_cdp_packet(raw: bytes) -> dict | None:
    """Parse raw Ethernet frame and extract CDP TLVs."""
    try:
        if len(raw) < 26:
            return None
        offset = 14                             # skip 14-byte Ethernet header
        # LLC (3 bytes)
        if raw[offset] != 0xAA or raw[offset+1] != 0xAA:
            return None
        offset += 3
        # SNAP (5 bytes)
        pid = struct.unpack("!H", raw[offset+3:offset+5])[0]
        if pid != 0x2000:                       # not CDP
            return None
        offset += 5
        # CDP header
        cdp_version = raw[offset]
        ttl          = raw[offset+1]
        offset += 4                             # skip checksum too

        n: dict = {"protocol": "CDP", "cdp_version": cdp_version,
                   "ttl": ttl, "timestamp": datetime.now().isoformat()}

        while offset + 4 <= len(raw):
            t = struct.unpack("!H", raw[offset:offset+2])[0]
            l = struct.unpack("!H", raw[offset+2:offset+4])[0]
            if l < 4:
                break
            v = raw[offset+4:offset+l]
            offset += l

            def s(b): return b.decode("utf-8", errors="replace").strip("\x00")

            if   t == 0x0001: n["hostname"]    = s(v)
            elif t == 0x0002: n["ip"]          = _parse_cdp_addr(v)
            elif t == 0x0003: n["remote_port"] = s(v)
            elif t == 0x0004:
                if len(v) >= 4:
                    cr = struct.unpack("!I", v[:4])[0]
                    n["capabilities_raw"] = cr
                    n["capabilities"] = [nm for b, nm in CDP_CAPABILITIES.items() if cr & b]
            elif t == 0x0005: n["software"]    = s(v)
            elif t == 0x0006: n["platform"]    = s(v)
            elif t == 0x0009: n["vtp_domain"]  = s(v)
            elif t == 0x000a:
                if len(v) >= 2:
                    n["native_vlan"] = struct.unpack("!H", v[:2])[0]
            elif t == 0x000b: n["duplex"]      = "full" if v[0] == 1 else "half"
            elif t == 0x0010:
                if len(v) >= 2:
                    n["power_mw"] = struct.unpack("!H", v[:2])[0]
            elif t == 0x0011:
                if len(v) >= 4:
                    n["mtu"] = struct.unpack("!I", v[:4])[0]

        return n if "hostname" in n else None
    except Exception:
        return None


def _parse_cdp_addr(data: bytes) -> str:
    try:
        num = struct.unpack("!I", data[:4])[0]
        off = 4
        for _ in range(num):
            pt = data[off];  off += 1
            pl = data[off];  off += 1
            proto = data[off:off+pl]; off += pl
            al = struct.unpack("!H", data[off:off+2])[0]; off += 2
            addr = data[off:off+al]; off += al
            if pl == 1 and proto == b'\xcc' and al == 4:
                return socket.inet_ntoa(addr)
    except Exception:
        pass
    return "unknown"

# ---------------------------------------------------------------------------
# Interface helpers
# ---------------------------------------------------------------------------
def _get_win_adapters() -> list[tuple]:
    """Use Get-NetAdapter (PowerShell) to get friendly interface names on Windows."""
    results = []
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
             "Get-NetAdapter | Select-Object Name,Status,MacAddress,InterfaceGuid | "
             "ConvertTo-Csv -NoTypeInformation"],
            stderr=subprocess.DEVNULL, text=True, timeout=8
        )
        lines = [l.strip().strip('"') for l in out.strip().splitlines()]
        if len(lines) < 2:
            return results
        headers = [h.strip('"') for h in lines[0].split(',')]
        for line in lines[1:]:
            if not line:
                continue
            vals   = [v.strip('"') for v in line.split(',')]
            row    = dict(zip(headers, vals))
            name   = row.get("Name", "")
            status = "UP" if row.get("Status", "").lower() in ("up", "connected") else "DOWN"
            mac    = row.get("MacAddress", "—").replace("-", ":").lower()
            guid   = row.get("InterfaceGuid", "").strip("{}")
            ip     = "—"
            # Try to match GUID with netifaces for IP address
            if NETIFACES_AVAILABLE and guid:
                for iface_id in netifaces.interfaces():
                    if guid.upper() in iface_id.upper():
                        a  = netifaces.ifaddresses(iface_id)
                        ip = a.get(netifaces.AF_INET, [{}])[0].get("addr", "—") or "—"
                        break
            if name:
                results.append((name, ip, mac, status))
    except Exception:
        pass
    return results


def get_interfaces() -> list[tuple]:
    """Return list of (friendly_name, ip, mac, status)."""
    ifaces = []

    if sys.platform == "win32":
        # Primary: Get-NetAdapter gives human-readable names (Ethernet, Wi-Fi, etc.)
        ifaces = _get_win_adapters()

    if not ifaces and NETIFACES_AVAILABLE:
        for iface in netifaces.interfaces():
            a   = netifaces.ifaddresses(iface)
            ip  = a.get(netifaces.AF_INET,  [{}])[0].get("addr", "") or "—"
            mac = a.get(netifaces.AF_LINK,  [{}])[0].get("addr", "") or "—"
            ifaces.append((iface, ip, mac, "UP"))

    if not ifaces and SCAPY_AVAILABLE:
        for iface in get_if_list():
            ifaces.append((iface, "—", "—", "UP"))

    if not ifaces:
        # Last resort: netsh
        try:
            out = subprocess.check_output(
                ["netsh", "interface", "show", "interface"],
                stderr=subprocess.DEVNULL, text=True, timeout=6
            )
            for line in out.splitlines():
                parts = line.split(None, 3)
                if len(parts) >= 4 and parts[0] in ("Enabled", "Habilitado", "Desabilitado", "Disabled"):
                    status = "UP" if parts[1] in ("Connected", "Conectado") else "DOWN"
                    ifaces.append((parts[3].strip(), "—", "—", status))
        except Exception:
            pass

    if not ifaces:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            ip = "127.0.0.1"
        ifaces = [
            ("Ethernet",  ip,          "—", "UP"),
            ("Wi-Fi",     "—",         "—", "DOWN"),
            ("Loopback",  "127.0.0.1", "—", "UP"),
        ]
    return ifaces

# ---------------------------------------------------------------------------
# Banner / UI helpers
# ---------------------------------------------------------------------------
def _ts() -> str:
    return f"[dim][{datetime.now().strftime('%H:%M:%S')}][/dim]"

def print_banner():
    console.print()
    colors = ["bright_green", "green", "bright_green", "green", "bright_green", "green"]
    for i, line in enumerate(BANNER.strip("\n").split("\n")):
        console.print(f"  [bold {colors[i % 6]}]{line}[/]")
    console.print(f"\n  [bold cyan]MonkeyMental Development Group — cdpr v{VERSION}[/]")
    console.print(f"  [bold white]Feito por Marcos Aosf — Versao 1.0 cdpr Windows[/]")
    console.print(f"  [dim]Cisco Discovery Protocol Reporter — Open Source[/]\n")

def _sep(title=""):
    if title:
        console.rule(f"[bold cyan]{title}[/]")
    else:
        console.rule(style="dim cyan")

# ---------------------------------------------------------------------------
# ★ PRIMARY OUTPUT — equivalent to: sudo cdpr -d enp0s25
#   Clean, direct: shows WHICH SWITCH and WHICH PORT this device is on
# ---------------------------------------------------------------------------
def print_port_result(n: dict, iface: str):
    """
    Main result box — the core function of CDPR.
    Tells the user exactly which switch and port their device is connected to.
    Mirrors the output format of the real CDPR tool on Linux/Ubuntu.
    """
    proto = n.get("protocol", "CDP")
    proto_color = "bright_green" if proto == "CDP" else "magenta"
    switch   = n.get("hostname",    "unknown")
    port     = n.get("remote_port", "unknown")
    sw_ip    = n.get("ip",          "unknown")
    platform = n.get("platform",    "unknown")

    # ── Compact "result" banner identical to real CDPR ──────────────────
    console.print()
    console.print(f"  {_ts()} [{proto_color}]●[/] [{proto_color}]{proto}[/] advertisement received on [bold green]{iface}[/]")
    console.print()

    # The KEY information — switch + port
    console.print(Panel(
        f"[bold white]Device is connected to:[/]\n\n"
        f"  [cyan]Switch / Device ID :[/]  [bold bright_yellow]{switch}[/]\n"
        f"  [cyan]Switch IP Address  :[/]  [bold yellow]{sw_ip}[/]\n"
        f"  [cyan]Switch Port (Port ID):[/] [bold bright_green]{port}[/]\n"
        f"  [cyan]Local Interface    :[/]  [bold green]{iface}[/]\n"
        f"  [cyan]Platform           :[/]  [bright_blue]{platform}[/]",
        title=f"[bold {proto_color}]  {proto} — Switch/Port Discovery  [/]",
        border_style=proto_color,
        padding=(1, 3),
    ))
    console.print()

def print_neighbor_basic(n: dict, iface: str):
    """Non-verbose output — shows essential CDP info, same as real CDPR default."""
    print_port_result(n, iface)

def _fmt_caps(caps: list) -> str:
    icons = {
        "Router": "🔀", "Switch": "🔁", "Host": "💻",
        "Trans-Bridge": "🌉", "IGMP capable": "📡",
        "VoIP Phone": "📞", "Repeater": "🔄",
    }
    return "  ".join(f"{icons.get(c, '•')} {c}" for c in caps) if caps else "—"

def print_neighbor_verbose(n: dict, iface: str, extra: bool = False):
    """Verbose output — all decoded TLVs (same as cdpr -v or -vv)."""
    proto = n.get("protocol", "CDP")
    pc    = "bright_green" if proto == "CDP" else "magenta"

    # First print the primary port result
    print_port_result(n, iface)

    _sep(f"{proto} TLV Decode")
    t = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
    t.add_column("Field", style="cyan", width=28, no_wrap=True)
    t.add_column("Value", style="white")

    def row(name, val, style="white"):
        styled = f"[{style}]{val}[/{style}]" if style != "white" else str(val)
        t.add_row(f"  {name}", styled)

    row("Device ID",          n.get("hostname",    "—"), "bold bright_yellow")
    row("IP Address",         n.get("ip",          "—"), "bold yellow")
    row("Port ID (remote)",   n.get("remote_port", "—"), "bold bright_green")
    row("Local Interface",    n.get("local_port",  iface), "green")
    row("Platform",           n.get("platform",    "—"), "bright_blue")
    row("Capabilities",       _fmt_caps(n.get("capabilities", [])))

    if n.get("software"):
        row("Software Version",  n["software"].split("\n")[0][:78], "dim white")

    row("CDP Version",        str(n.get("cdp_version", "—")))
    row("TTL / Holdtime",     f"{n.get('ttl', n.get('holdtime', '—'))} sec")

    if n.get("native_vlan") is not None:
        row("Native VLAN",    str(n["native_vlan"]),  "bright_magenta")
    if n.get("duplex"):
        d     = n["duplex"]
        color = "bright_green" if d == "full" else "yellow"
        row("Duplex",         d.upper(), color)
    if n.get("vtp_domain") is not None:
        row("VTP Mgmt Domain", n["vtp_domain"] or "(none)", "dim")
    if n.get("mtu"):
        row("MTU",            f"{n['mtu']} bytes")
    if n.get("power_mw"):
        row("Power Consumption", f"{n['power_mw']} mW  ({n['power_mw']/1000:.1f} W)")
    if n.get("mgmt_addr"):
        row("Mgmt Address",   n["mgmt_addr"])
    if n.get("system_name"):
        row("System Name",    n["system_name"])
    row("Captured At",        n.get("timestamp", "—"), "dim")

    if extra:
        if n.get("capabilities_raw") is not None:
            row("Capabilities (hex)", f"0x{n['capabilities_raw']:08x}")
        row("MAC Address",    n.get("mac", "—"),      "dim")
        row("Protocol",       proto)

    console.print(t)
    _sep()
    console.print()

def build_neighbor_table(nd: dict) -> Table:
    """Summary table of all captured neighbors."""
    t = Table(
        title="[bold cyan]CDP/LLDP Neighbor Table[/]",
        box=box.ROUNDED, border_style="cyan",
        header_style="bold bright_cyan",
        show_lines=True, expand=True,
    )
    t.add_column("Device",      style="bold bright_yellow", min_width=20)
    t.add_column("IP Address",  style="yellow",             min_width=15)
    t.add_column("Switch Port", style="bold green",         min_width=24)
    t.add_column("Platform",    style="bright_blue",        min_width=22)
    t.add_column("VLAN",        style="magenta",            min_width=6)
    t.add_column("Protocol",    min_width=5)
    t.add_column("Time",        style="dim",                min_width=8)

    for n in nd.values():
        proto = n.get("protocol", "CDP")
        ps    = f"[bright_green]{proto}[/]" if proto == "CDP" else f"[magenta]{proto}[/]"
        ts_   = n.get("timestamp", "")
        time_ = ts_[11:19] if len(ts_) > 11 else "—"
        t.add_row(
            n.get("hostname",    "—"),
            n.get("ip",         "—"),
            n.get("remote_port","—"),
            n.get("platform",   "—")[:24],
            str(n.get("native_vlan", "—")),
            ps, time_,
        )
    return t

# ---------------------------------------------------------------------------
# Capture engines
# ---------------------------------------------------------------------------
def _capture_real(iface: str, args, on_neighbor):
    global capture_running, packets_received

    scapy_iface = iface
    if sys.platform == "win32":
        win_adapters = _get_win_adapters()
        matched_name = None
        
        # 1. Exact match
        for name, ip, mac, status in win_adapters:
            if name.lower() == iface.lower():
                matched_name = name
                break
                
        # 2. Partial match (starts with) if not found
        if not matched_name:
            for name, ip, mac, status in win_adapters:
                if name.lower().startswith(iface.lower()):
                    matched_name = name
                    break
                    
        if matched_name:
            # We need the GUID. Let's call Get-NetAdapter again to find the GUID of this specific name
            try:
                out = subprocess.check_output(
                    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                     f"Get-NetAdapter -Name '{matched_name}' | Select-Object -ExpandProperty InterfaceGuid"],
                    stderr=subprocess.DEVNULL, text=True, timeout=5
                )
                guid = out.strip().strip("{}")
                if guid:
                    scapy_iface = f"\\Device\\NPF_{{{guid}}}"
            except Exception:
                pass

    def handle(pkt):
        global packets_received
        if not capture_running:
            return True
        raw = bytes(pkt)
        dst = ":".join(f"{b:02x}" for b in raw[:6])

        if dst == CDP_MULTICAST and not args.lldp_only:
            nb = decode_cdp_packet(raw)
            if nb:
                nb["iface"]      = iface
                nb.setdefault("local_port", iface)
                packets_received += 1
                on_neighbor(nb)

        elif dst == LLDP_MULTICAST and not args.cdp_only:
            nb = {
                "protocol":    "LLDP",
                "hostname":    "lldp-neighbor",
                "ip":          "unknown",
                "remote_port": "unknown",
                "iface":       iface,
                "timestamp":   datetime.now().isoformat(),
            }
            packets_received += 1
            on_neighbor(nb)

    bpf = ""
    if not args.lldp_only:
        bpf += f"ether dst {CDP_MULTICAST}"
    if not args.cdp_only:
        if bpf:
            bpf += " or "
        bpf += f"ether dst {LLDP_MULTICAST}"

    try:
        sniff(iface=scapy_iface, filter=bpf, prn=handle,
              store=False, stop_filter=lambda p: not capture_running)
    except Exception as e:
        err = str(e)
        if "winpcap" in err.lower() or "npcap" in err.lower() or "layer 2" in err.lower() or "libpcap" in err.lower():
            console.print()
            console.print(Panel(
                "[red]Npcap nao detectado ou nao esta ativo ainda.[/]\n\n"
                "[yellow]Execute como Administrador:[/]\n"
                "  Clique com botao direito no CMD → 'Executar como administrador'\n"
                "  Depois rode: [bold green]cdpr -d Ethernet[/]\n\n"
                "[dim]Se acabou de instalar o Npcap, reinicie o terminal.[/]\n\n"
                "[cyan]Alternativa — rodar em modo demo:[/]\n"
                "  [bold]cdpr -d Ethernet --demo[/]",
                title="[red]Npcap necessario[/]",
                border_style="red",
            ))
            console.print()
        else:
            console.print(f"\n  [red][ERRO] Falha na captura: {e}[/]\n")


def _capture_demo(iface: str, args, on_neighbor):
    global capture_running, packets_received

    def make(proto=None):
        if args.lldp_only:   p = "LLDP"
        elif args.cdp_only:  p = "CDP"
        else:                p = proto or random.choice(["CDP","CDP","LLDP"])
        return generate_demo_neighbor(iface, p)

    for _ in range(random.randint(2, 4)):
        if not capture_running:
            return
        time.sleep(random.uniform(1.5, 3.5))
        packets_received += 1
        on_neighbor(make())

    if args.continuous:
        while capture_running:
            time.sleep(random.uniform(20, 45))
            if not capture_running:
                break
            packets_received += 1
            on_neighbor(make())

# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------
def report_to_server(url: str, n: dict, user=None, pwd=None):
    if not REQUESTS_AVAILABLE:
        console.print(f"  [yellow][AVISO] 'requests' nao instalado — nao e possivel reportar[/]")
        return
    try:
        auth = (user, pwd) if user and pwd else None
        r = _requests.post(url, json=n, auth=auth, timeout=5)
        if r.status_code in (200, 201, 204):
            console.print(f"  {_ts()} [green]✓ Reportado ({r.status_code})[/]")
        else:
            console.print(f"  {_ts()} [yellow]⚠ Servidor retornou {r.status_code}[/]")
    except Exception as e:
        console.print(f"  {_ts()} [red]✗ Falha no report: {e}[/]")

# ---------------------------------------------------------------------------
# Main capture session
# ---------------------------------------------------------------------------
def run_capture(args, iface: str):
    global capture_running, neighbors, packets_received

    capture_running   = True
    packets_received  = 0
    neighbors         = {}
    use_demo = args.demo or not SCAPY_AVAILABLE

    if not args.quiet:
        print_banner()

    if use_demo and not args.demo:
        console.print(Panel(
            "[yellow]Scapy/Npcap nao disponivel — rodando em [bold]MODO DEMO[/bold].\n"
            "Instale o Npcap (https://npcap.com) e 'pip install scapy' para captura real.",
            title="[yellow]⚠ Modo Demo[/]", border_style="yellow",
        ))
        console.print()

    # Status panel
    mode_parts = []
    if args.lldp_only:  mode_parts.append("[magenta]LLDP 802.1AB[/]")
    elif args.cdp_only: mode_parts.append("[bright_green]CDP[/]")
    else:               mode_parts.append("[bright_green]CDP[/] + [magenta]LLDP[/]")
    if args.continuous: mode_parts.append("[cyan]Continuo[/]")
    if args.silent:     mode_parts.append("[dim]Silent[/]")

    verbosity = "Extra Verbose (-vv)" if args.extra_verbose else \
                ("Verbose (-v)"       if args.verbose       else "Padrao")
    engine    = "[dim]Demo Simulator[/]" if use_demo else "[bright_green]Captura Real (Scapy+Npcap)[/]"

    if not args.quiet:
        console.print(Panel(
            f"[bold]Interface :[/]  [bold green]{iface}[/]\n"
            f"[bold]Modo      :[/]  {', '.join(mode_parts)}\n"
            f"[bold]Verbosity :[/]  [yellow]{verbosity}[/]\n"
            f"[bold]Timeout   :[/]  [cyan]{args.timeout}s[/]  "
            f"[dim](Ctrl+C para parar)[/]\n"
            f"[bold]Engine    :[/]  {engine}",
            title="[bold cyan]Iniciando Captura[/]",
            border_style="cyan",
        ))
        console.print()

    reported_keys = set()
    export_data   = []

    def on_neighbor(n: dict):
        key = n.get("hostname", n.get("mac", str(packets_received)))
        with capture_lock:
            neighbors[key] = n

        if args.quiet:
            # Machine-readable: switch:port  (same as real CDPR -q)
            print(f"{n.get('hostname','?')}:{n.get('remote_port','?')}")
        elif args.extra_verbose:
            print_neighbor_verbose(n, iface, extra=True)
        elif args.verbose:
            print_neighbor_verbose(n, iface, extra=False)
        else:
            print_neighbor_basic(n, iface)       # ← THE PRIMARY OUTPUT

        if args.report_url and key not in reported_keys:
            report_to_server(args.report_url, n, args.username, args.password)
            reported_keys.add(key)

        export_data.append(n)

        if not args.continuous and not args.quiet:
            console.print(f"  {_ts()} [dim]Use [bold]-c[/] para captura continua.[/]\n")

    # ── Spinner progress bar ──────────────────────────────────────────────
    with Progress(
        SpinnerColumn(spinner_name="dots2", style="cyan"),
        TextColumn("[cyan]Aguardando pacotes CDP/LLDP...[/]"),
        BarColumn(bar_width=28, style="dim cyan", complete_style="cyan"),
        TextColumn("[dim]{task.fields[pkts]} pacote(s)[/dim]"),
        TimeElapsedColumn(),
        console=console, transient=True,
    ) as prog:
        task = prog.add_task("cap", total=args.timeout, pkts=0)

        cap_fn = _capture_demo if use_demo else _capture_real
        t = threading.Thread(target=cap_fn, args=(iface, args, on_neighbor), daemon=True)
        t.start()

        start = time.time()
        while capture_running:
            elapsed = time.time() - start
            prog.update(task, completed=min(elapsed, args.timeout), pkts=packets_received)
            if elapsed >= args.timeout:
                capture_running = False
                break
            if not args.continuous and packets_received > 0:
                time.sleep(0.4)
                capture_running = False
                break
            if args.max_count and packets_received >= args.max_count:
                capture_running = False
                break
            time.sleep(0.2)

    t.join(timeout=2)

    # ── Final summary ─────────────────────────────────────────────────────
    if not args.quiet:
        console.print()
        _sep("Captura Encerrada")
        console.print(f"\n  {_ts()} Pacotes recebidos : [bold bright_green]{packets_received}[/]")
        console.print(f"  {_ts()} Vizinhos unicos   : [bold bright_green]{len(neighbors)}[/]")
        console.print()
        if neighbors:
            console.print(build_neighbor_table(neighbors))
            console.print()

    if args.export_file and export_data:
        try:
            with open(args.export_file, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=2, default=str)
            console.print(f"  {_ts()} [green]✓ Exportado para [bold]{args.export_file}[/][/]")
        except Exception as e:
            console.print(f"  {_ts()} [red]✗ Falha ao exportar: {e}[/]")

# ---------------------------------------------------------------------------
# Interface listing command (-l)
# ---------------------------------------------------------------------------
def cmd_list_interfaces() -> list:
    ifaces = get_interfaces()
    t = Table(
        title="[bold cyan]Interfaces de Rede Disponiveis[/]",
        box=box.ROUNDED, border_style="cyan",
        header_style="bold bright_cyan", show_lines=True,
    )
    t.add_column("#",         style="dim",         width=4)
    t.add_column("Interface", style="bold green",  width=22)
    t.add_column("Endereco IPv4", style="yellow",  width=18)
    t.add_column("MAC",       style="bright_blue", width=20)
    t.add_column("Status",    width=10)

    for idx, (name, ip, mac, status) in enumerate(ifaces, 1):
        ss = "[bold green]UP[/]" if status == "UP" else "[red]DOWN[/]"
        t.add_row(str(idx), name, ip, mac, ss)

    console.print(t)
    console.print(f"  {_ts()} [dim]{len(ifaces)} interface(s) encontrada(s)[/]\n")
    return ifaces

# ---------------------------------------------------------------------------
# Help (-h)
# ---------------------------------------------------------------------------
def cmd_help():
    print_banner()
    console.print(Panel(
        """[bold cyan]Uso:[/] [bold white]cdpr[/] [OPCOES]

[bold yellow]━━ COMANDO PRINCIPAL (equivalente ao Ubuntu: sudo cdpr -d enp0s25) ━━[/]
  [bold bright_green]cdpr -d Ethernet[/]         Mostra em qual switch e porta este dispositivo esta conectado
  [bold bright_green]cdpr -d "Wi-Fi" -v[/]        Mesmo, com decodificacao de todos os TLVs CDP

[bold yellow]━━ Selecao de Interface ━━[/]
  [bold green]-l[/]                 Listar todas as interfaces de rede
  [bold green]-i[/]                 Interativo — selecionar interface pelo menu
  [bold green]-d[/] INTERFACE       Especificar interface (ex: Ethernet, Wi-Fi, eth0, enp0s25)

[bold yellow]━━ Modos de Captura ━━[/]
  [bold green]-o[/]                 Somente CDP
  [bold green]-a[/]                 Somente LLDP 802.1AB
  [bold green]-c[/]                 Continuo — nao para apos o primeiro pacote
  [bold green]-s[/]                 Silent — suprime pacote de trigger inicial

[bold yellow]━━ Verbosidade ━━[/]
  [bold green]-v[/]                 Verbose — decodifica todos os TLVs conhecidos
  [bold green]-vv[/]                Extra verbose — TLVs conhecidos + desconhecidos
  [bold green]-q[/]                 Silencioso — saida legivel por maquina (switch:porta)

[bold yellow]━━ Temporização ━━[/]
  [bold green]-t[/] SEGUNDOS        Timeout antes de encerrar (padrao: 60)
  [bold green]-n[/] N               Parar apos N pacotes recebidos

[bold yellow]━━ Relatorio / Exportacao ━━[/]
  [bold green]-r[/] URL             Enviar dados para servidor (HTTP POST JSON)
  [bold green]-u[/] USUARIO         Usuario para autenticacao no servidor
  [bold green]-p[/] SENHA           Senha para autenticacao no servidor
  [bold green]-e[/] ARQUIVO         Exportar dados capturados para arquivo JSON

[bold yellow]━━ Outros ━━[/]
  [bold green]-h[/]                 Esta ajuda
  [bold green]--version[/]          Versao
  [bold green]--demo[/]             Modo demo/simulacao (sem hardware/Npcap necessario)

[bold yellow]━━ Exemplos ━━[/]
  [dim]cdpr -l[/]                          Listar interfaces
  [dim]cdpr -d Ethernet[/]                 Ver switch+porta (interface Ethernet)
  [dim]cdpr -d Ethernet -v[/]              Verbose: todos os campos CDP
  [dim]cdpr -d Ethernet -vv -c -t 120[/]   Extra verbose, 2 min continuo
  [dim]cdpr -d Ethernet -c[/]             Continuo ate Ctrl+C
  [dim]cdpr -d Ethernet -a[/]             Somente LLDP
  [dim]cdpr -d Ethernet -q[/]             Saida: switch:porta (script-friendly)
  [dim]cdpr -d Ethernet -c -r http://srv/api[/]  Reportar ao servidor
  [dim]cdpr -d Ethernet -v -e saida.json[/]       Exportar para JSON
  [dim]cdpr --demo -v -c[/]              Demo sem hardware

[bold yellow]━━ Equivalencias Linux/Ubuntu ━━[/]
  Ubuntu : [bold]sudo cdpr -d enp0s25[/]       →  Windows: [bold bright_green]cdpr -d Ethernet[/]
  Ubuntu : [bold]sudo cdpr -d enp0s25 -v[/]    →  Windows: [bold bright_green]cdpr -d Ethernet -v[/]
  Ubuntu : [bold]sudo cdpr -d enp0s25 -c[/]    →  Windows: [bold bright_green]cdpr -d Ethernet -c[/]
  Ubuntu : [bold]sudo cdpr -d enp0s25 -vv[/]   →  Windows: [bold bright_green]cdpr -d Ethernet -vv[/]
""",
        title="[bold cyan]CDPR 2.4 — Cisco Discovery Protocol Reporter[/]",
        subtitle="[dim]MonkeyMental Development Group[/]",
        border_style="cyan", padding=(1, 2),
    ))

# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------
def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cdpr", add_help=False)
    p.add_argument("-o",  dest="cdp_only",    action="store_true")
    p.add_argument("-a",  dest="lldp_only",   action="store_true")
    p.add_argument("-c",  dest="continuous",  action="store_true")
    p.add_argument("-s",  dest="silent",      action="store_true")
    p.add_argument("-l",  dest="list_ifaces", action="store_true")
    p.add_argument("-i",  dest="interactive", action="store_true")
    p.add_argument("-d",  dest="device",      metavar="INTERFACE")
    p.add_argument("-v",  dest="verbose",     action="store_true")
    p.add_argument("-q",  dest="quiet",       action="store_true")
    p.add_argument("-t",  dest="timeout",     type=int, default=60, metavar="SEC")
    p.add_argument("-n",  dest="max_count",   type=int, default=0,  metavar="N")
    p.add_argument("-r",  dest="report_url",  metavar="URL")
    p.add_argument("-u",  dest="username",    metavar="USER")
    p.add_argument("-p",  dest="password",    metavar="PASS")
    p.add_argument("-e",  dest="export_file", metavar="FILE")
    p.add_argument("-h",  "--help",    dest="show_help",    action="store_true")
    p.add_argument("--version",        dest="show_version", action="store_true")
    p.add_argument("--demo",           dest="demo",         action="store_true")
    return p

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    global capture_running

    def _sigint(sig, frame):
        global capture_running
        capture_running = False
        console.print(f"\n\n  {_ts()} [yellow]Interrompido pelo usuario.[/]")
        if neighbors:
            console.print()
            console.print(build_neighbor_table(neighbors))
        console.print()
        sys.exit(0)

    signal.signal(signal.SIGINT, _sigint)

    # Handle -vv before argparse
    argv = sys.argv[1:]
    extra_verbose = "-vv" in argv
    if extra_verbose:
        argv = [a for a in argv if a != "-vv"] + ["-v"]

    parser = _build_parser()
    args   = parser.parse_args(argv)
    args.extra_verbose = extra_verbose

    # --version
    if args.show_version:
        console.print(f"[bold cyan]cdpr[/] v[bold]{VERSION}[/] — MonkeyMental Development Group")
        sys.exit(0)

    # -h or no args
    if args.show_help or len(sys.argv) == 1:
        cmd_help()
        sys.exit(0)

    # -l
    if args.list_ifaces:
        print_banner()
        cmd_list_interfaces()
        sys.exit(0)

    # Determine interface
    iface = args.device

    if not iface and args.interactive:
        print_banner()
        ifaces = cmd_list_interfaces()
        if not ifaces:
            console.print("[red]Nenhuma interface encontrada.[/]")
            sys.exit(1)
        choice = Prompt.ask(
            "  [bold cyan]Selecione a interface (numero ou nome)[/]",
            default="1",
        )
        try:
            iface = ifaces[int(choice) - 1][0]
        except (ValueError, IndexError):
            iface = choice
        console.print()

    if not iface:
        # Auto-detect
        ifaces = get_interfaces()
        for name, ip, mac, status in ifaces:
            if status == "UP" and name.lower() not in ("lo", "loopback", "localhost"):
                iface = name
                break
        if not iface and ifaces:
            iface = ifaces[0][0]
        if not iface:
            iface = "Ethernet"
        if not args.quiet:
            console.print(f"  [dim]Interface nao especificada — usando: [bold]{iface}[/][/]\n")

    run_capture(args, iface)


if __name__ == "__main__":
    main()
