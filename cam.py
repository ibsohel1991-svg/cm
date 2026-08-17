#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
IP Range Camera Scanner – NeonX Edition (Fixed & Fortified)
Author: 𝓜𝓐𝓽𝓻𝓲𝔁𝓮𝓼 𝓔𝔁𝓹𝓵𝓸𝓲𝓽𝓮𝓻 (𝓢𝓞𝓱𝓮𝓵 𝓘𝓫)
Team: KHAN CYBER ARMY
Description: Blazing fast IP camera scanner with ultra‑modern UI.
License: MIT
Termux Compatible: Yes
"""

import socket
import threading
from queue import Queue
import ipaddress
from datetime import datetime
import time
import sys
import signal
import os
import re
import multiprocessing
import subprocess
import platform

# ── Color handling ──────────────────────
try:
    from colorama import Fore, Style, init
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False
    class Fore:
        GREEN = '\033[92m'; RED = '\033[91m'; YELLOW = '\033[93m'
        CYAN = '\033[96m'; WHITE = '\033[97m'; MAGENTA = '\033[95m'
        BLUE = '\033[94m'; RESET = '\033[0m'
    class Style:
        RESET_ALL = '\033[0m'; BRIGHT = '\033[1m'; DIM = '\033[2m'

# ── Globals ────────────────────────────
CCTV_OUTPUT = "CCTV_Found.txt"
socket.setdefaulttimeout(0.25)
detected_ips = set()
stop_scan = False
pause_scan = False

# ── Spinner ────────────────────────────
_spinner_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
_spin_idx = 0
def spin():
    global _spin_idx
    c = _spinner_chars[_spin_idx % len(_spinner_chars)]
    _spin_idx += 1
    return c

# ── UI Helpers ─────────────────────────
def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def fancy_box(text, border_color=Fore.CYAN, padding=2):
    lines = text.splitlines()
    max_len = max(len(line) for line in lines) if lines else 0
    h = '═' * (max_len + padding * 2)
    print(f"{border_color}╔{h}╗{Style.RESET_ALL}")
    for line in lines:
        print(f"{border_color}║{Style.RESET_ALL} {line.center(max_len)} {border_color}║{Style.RESET_ALL}")
    print(f"{border_color}╚{h}╝{Style.RESET_ALL}")

# ── Banner with ASCII art ──────────────
def print_banner():
    clear_screen()
    ascii_art = f"""
{Fore.RED}{Style.BRIGHT}
░█─▄▀ ░█─░█ ─█▀▀█ ░█▄─░█ 　 ░█▀▀█ ░█──░█ ░█▀▀█ ░█▀▀▀ ░█▀▀█ 　 ─█▀▀█ ░█▀▀█ ░█▀▄▀█ ░█──░█ 
░█▀▄─ ░█▀▀█ ░█▄▄█ ░█░█░█ 　 ░█─── ░█▄▄▄█ ░█▀▀▄ ░█▀▀▀ ░█▄▄▀ 　 ░█▄▄█ ░█▄▄▀ ░█░█░█ ░█▄▄▄█ 
░█─░█ ░█─░█ ░█─░█ ░█──▀█ 　 ░█▄▄█ ──░█── ░█▄▄█ ░█▄▄▄ ░█─░█ 　 ░█─░█ ░█─░█ ░█──░█ ──░█──{Style.RESET_ALL}
"""
    subtitle = f"{Fore.YELLOW}{Style.BRIGHT}𝓜𝓐𝓽𝓻𝓲𝔁𝓮𝓼 𝓔𝔁𝓹𝓵𝓸𝓲𝓽𝓮𝓻 (𝓢𝓞𝓱𝓮𝓵 𝓘𝓫){Style.RESET_ALL}"
    tagline = f"{Fore.MAGENTA}IP Range Camera Scanner – NeonX Edition{Style.RESET_ALL}"
    print(f"{Fore.CYAN}{'═' * 68}{Style.RESET_ALL}")
    print(ascii_art)
    print(f"{Fore.CYAN}{'─' * 68}{Style.RESET_ALL}")
    print(subtitle.center(68))
    print(tagline.center(68))
    print(f"{Fore.CYAN}{'═' * 68}{Style.RESET_ALL}\n")
    print(f"{Fore.GREEN}[⚡] {Fore.WHITE}Dev:{Style.RESET_ALL} {Fore.YELLOW}𝓜𝓐𝓽𝓻𝓲𝔁𝓮𝓼 𝓔𝔁𝓹𝓵𝓸𝓲𝓽𝓮𝓻{Style.RESET_ALL}")
    print(f"{Fore.GREEN}[🛡️] {Fore.WHITE}Team:{Style.RESET_ALL} {Fore.CYAN}KHAN CYBER ARMY{Style.RESET_ALL}\n")

# ── Network utilities ──────────────────
def validate_ip(ip_str):
    try:
        ipaddress.IPv4Address(ip_str)
        return True
    except:
        return False

def get_default_gateway():
    try:
        system = platform.system()
        if system == "Windows":
            result = subprocess.run(['ipconfig'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if 'Default Gateway' in line:
                    parts = line.split(':')
                    if len(parts) > 1 and validate_ip(parts[1].strip()):
                        return parts[1].strip()
        else:
            try:
                result = subprocess.run(['ip', 'route'], capture_output=True, text=True)
                for line in result.stdout.split('\n'):
                    if 'default' in line:
                        parts = line.split()
                        if len(parts) > 2 and validate_ip(parts[2]):
                            return parts[2]
            except:
                pass
            result = subprocess.run(['route', '-n', 'get', 'default'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if 'gateway:' in line:
                    gw = line.split(':')[1].strip()
                    if validate_ip(gw):
                        return gw
        return "Not Found"
    except:
        return "Not Found"

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "Not Found"

def get_subnet():
    """Return the first three octets of the local IP, e.g., '192.168.1'"""
    local_ip = get_local_ip()
    if local_ip != "Not Found" and validate_ip(local_ip):
        return '.'.join(local_ip.split('.')[:3])
    return None

def extract_title(html_content):
    try:
        match = re.search(r'<title[^>]*>(.*?)</title>', html_content, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else "No Title Found"
    except:
        return "Error Extracting Title"

# ── Trace route mode ──────────────────
def trace_route():
    clear_screen()
    fancy_box("🔍 TRACE ROUTE MODE 🔍", Fore.MAGENTA)
    target = "google.com"
    print(f"\n{Fore.GREEN}[i] Target: {Fore.CYAN}{target}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}[*] Tracing route...{Style.RESET_ALL}\n")
    try:
        system = platform.system()
        if system == "Windows":
            cmd = ['tracert', '-d', '-h', '30', '-w', '1000', target]
        else:
            cmd = ['traceroute', '-n', '-m', '30', '-w', '1', target]
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        hop = 0
        for line in iter(process.stdout.readline, ''):
            line = line.strip()
            if '*' in line or 'timeout' in line.lower():
                print(f"{Fore.RED}{line}{Style.RESET_ALL}")
            elif any(c.isdigit() for c in line) and ('ms' in line.lower() or '<' in line):
                hop += 1
                print(f"{Fore.GREEN}[Hop {hop:2d}] {line}{Style.RESET_ALL}")
            else:
                print(f"{Fore.CYAN}{line}{Style.RESET_ALL}")
        process.wait()
        print(f"\n{Fore.GREEN}[✓] Trace complete! Total hops: {hop}{Style.RESET_ALL}")
    except FileNotFoundError:
        print(f"{Fore.RED}[!] Traceroute not found. Install it (pkg install inetutils).{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}[!] Error: {e}{Style.RESET_ALL}")
    input(f"\n{Fore.CYAN}Press Enter to continue...{Style.RESET_ALL}")

# ── Super fast camera scan ────────────
def super_fast_scan():
    clear_screen()
    fancy_box("⚡ SUPER FAST CAMERA SCAN ⚡", Fore.RED)
    print(f"{Fore.YELLOW}[i] Maximum threads, blazing speed.{Style.RESET_ALL}\n")
    while True:
        start_ip = input(f"{Fore.GREEN}Enter Start IP: {Style.RESET_ALL}").strip()
        if not validate_ip(start_ip):
            print(f"{Fore.RED}[!] Invalid IP!{Style.RESET_ALL}")
            continue
        break
    end_ip = input(f"{Fore.GREEN}Enter End IP (or Enter for single): {Style.RESET_ALL}").strip()
    ip_list = []
    if not end_ip:
        ip_list = [start_ip]
    else:
        if validate_ip(end_ip):
            start_int = int(ipaddress.IPv4Address(start_ip))
            end_int = int(ipaddress.IPv4Address(end_ip))
            if start_int > end_int:
                print(f"{Fore.RED}[!] Start > End, using single IP.{Style.RESET_ALL}")
                ip_list = [start_ip]
            else:
                ip_list = [str(ipaddress.IPv4Address(i)) for i in range(start_int, end_int+1)]
        else:
            print(f"{Fore.RED}[!] Invalid End IP, using single IP.{Style.RESET_ALL}")
            ip_list = [start_ip]

    cpu_count = multiprocessing.cpu_count()
    max_threads = min(500, cpu_count * 50)
    print(f"\n{Fore.CYAN}[i] CPUs: {cpu_count} | Threads: {max_threads}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}[*] Scanning {len(ip_list)} IPs...{Style.RESET_ALL}")

    results = []
    results_lock = threading.Lock()
    scan_queue = Queue()
    start_time = time.time()

    def worker():
        while True:
            try:
                ip, port = scan_queue.get(timeout=0.5)
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(0.5)
                    if sock.connect_ex((ip, port)) == 0:
                        try:
                            http_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                            http_sock.settimeout(1)
                            http_sock.connect((ip, port))
                            request = f'GET / HTTP/1.1\r\nHost: {ip}\r\nConnection: close\r\n\r\n'
                            http_sock.send(request.encode())
                            response = b''
                            http_sock.settimeout(2)
                            while True:
                                try:
                                    data = http_sock.recv(4096)
                                    if not data: break
                                    response += data
                                    if len(response) > 30000: break
                                except: break
                            http_sock.close()
                            if response:
                                resp_str = response.decode('utf-8', errors='ignore')
                                title = extract_title(resp_str)
                                server_match = re.search(r'Server: ([^\r\n]+)', resp_str, re.IGNORECASE)
                                server = server_match.group(1) if server_match else "Unknown"
                                url = f"http://{ip}:{port}" if port != 80 else f"http://{ip}"
                                camera_type = None
                                title_lower = title.lower()
                                if 'web service' in title_lower or 'WEB SERVICE' in resp_str:
                                    camera_type = "Camera - WEB SERVICE"
                                elif 'web' in title_lower:
                                    camera_type = "Camera - WEB"
                                elif 'login' in title_lower:
                                    camera_type = "Camera - Login"
                                elif 'login.asp' in resp_str:
                                    camera_type = "Camera - HIK Vision"
                                elif 'dvr' in title_lower or 'camera' in title_lower:
                                    camera_type = "Camera - DVR"
                                elif 'ipcam' in title_lower or 'ip cam' in title_lower:
                                    camera_type = "Camera - IP Camera"
                                if camera_type:
                                    with results_lock:
                                        results.append({
                                            'ip': ip, 'port': port, 'title': title,
                                            'server': server, 'url': url, 'type': camera_type
                                        })
                                        print(f"{Fore.GREEN}[✓] {camera_type}: {url}{Style.RESET_ALL}")
                        except: pass
                    sock.close()
                except: pass
                scan_queue.task_done()
            except: break

    threads = []
    for _ in range(max_threads):
        t = threading.Thread(target=worker, daemon=True)
        t.start()
        threads.append(t)

    for ip in ip_list:
        for port in [80, 8080]:
            scan_queue.put((ip, port))

    # Animated spinner while scanning
    while not scan_queue.empty():
        sys.stdout.write(f"\r{Fore.YELLOW}{spin()} Scanning... {Style.RESET_ALL}")
        sys.stdout.flush()
        time.sleep(0.1)
    print("\r" + " " * 30 + "\r", end="")

    scan_queue.join()
    elapsed = time.time() - start_time

    print(f"\n{Fore.CYAN}{'═' * 50}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}[✓] SUPER FAST SCAN COMPLETE!{Style.RESET_ALL}")
    if results:
        print(f"{Fore.RED}[*] Found {len(results)} CAMERAS:{Style.RESET_ALL}\n")
        for idx, r in enumerate(results, 1):
            print(f"{Fore.CYAN}[{idx}] {r['ip']}:{r['port']}{Style.RESET_ALL}")
            print(f"    Title: {Fore.YELLOW}{r['title']}{Style.RESET_ALL}")
            print(f"    Server: {Fore.YELLOW}{r['server']}{Style.RESET_ALL}")
            print(f"    Type: {Fore.RED}{r['type']}{Style.RESET_ALL}")
            print(f"    URL: {Fore.WHITE}{r['url']}{Style.RESET_ALL}\n")
        try:
            with open("SuperFastScan_Results.txt", 'w', encoding='utf-8') as f:
                f.write("="*60 + "\nCAMERAS FOUND\n" + "="*60 + "\n\n")
                for r in results:
                    f.write(f"IP: {r['ip']}:{r['port']}\nTitle: {r['title']}\nServer: {r['server']}\nType: {r['type']}\nURL: {r['url']}\n" + "-"*60 + "\n\n")
            print(f"{Fore.GREEN}[✓] Saved to SuperFastScan_Results.txt{Style.RESET_ALL}")
        except: pass
    else:
        print(f"{Fore.YELLOW}[!] No cameras found.{Style.RESET_ALL}")
    print(f"\n{Fore.CYAN}[i] Scanned: {len(ip_list)} IPs | Found: {len(results)} | Time: {elapsed:.2f}s{Style.RESET_ALL}")
    input(f"\n{Fore.CYAN}Press Enter to continue...{Style.RESET_ALL}")

# ── Neighbours RTSP scanner ────────────
def neighbours_camera_scanner():
    clear_screen()
    fancy_box("📷 NEIGHBOURS CAMERA SCANNER 📷", Fore.MAGENTA)
    subnet = get_subnet()
    if not subnet:
        print(f"{Fore.RED}[!] Could not detect local subnet. Ensure you are connected to a network.{Style.RESET_ALL}")
        input("Press Enter...")
        return
    print(f"{Fore.GREEN}[i] Subnet: {Fore.CYAN}{subnet}.x{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}[*] Probing RTSP (port 554)...{Style.RESET_ALL}\n")
    ips = [f"{subnet}.{i}" for i in range(1, 255)]
    results = []
    results_lock = threading.Lock()

    def is_rtsp(ip):
        try:
            s = socket.socket(); s.settimeout(0.3)
            ok = s.connect_ex((ip, 554)) == 0
            s.close()
            return ok
        except: return False

    def dahua_name(ip):
        try:
            s = socket.socket(); s.settimeout(0.5)
            s.connect((ip, 37777))
            data = s.recv(512).decode(errors="ignore")
            s.close()
            m = re.search(r"DH-[A-Z0-9\-]+", data)
            return m.group(0) if m else None
        except: return None

    def hikvision_name(ip):
        try:
            s = socket.socket(); s.settimeout(0.5)
            s.connect((ip, 8000))
            data = s.recv(512).decode(errors="ignore")
            s.close()
            return "HIKVISION CAMERA" if "Hikvision" in data else None
        except: return None

    def scan_ip(ip):
        if not is_rtsp(ip): return
        name = dahua_name(ip) or hikvision_name(ip) or "RTSP CAMERA"
        with results_lock:
            results.append({'ip': ip, 'name': name, 'rtsp_url': f"rtsp://{ip}:554"})
            print(f"{Fore.GREEN}[✓] {ip} - {name}{Style.RESET_ALL}")

    THREADS = 80
    chunks = [ips[i::THREADS] for i in range(THREADS)]
    threads = []
    for chunk in chunks:
        t = threading.Thread(target=lambda c=chunk: [scan_ip(ip) for ip in c], daemon=True)
        t.start()
        threads.append(t)

    # Animated spinner while threads alive
    while any(t.is_alive() for t in threads):
        sys.stdout.write(f"\r{Fore.YELLOW}{spin()} Scanning network... {Style.RESET_ALL}")
        sys.stdout.flush()
        time.sleep(0.1)
    print("\r" + " " * 30 + "\r", end="")
    for t in threads: t.join()

    print(f"\n{Fore.CYAN}{'═' * 50}{Style.RESET_ALL}")
    if results:
        print(f"{Fore.RED}[*] Found {len(results)} RTSP CAMERAS:{Style.RESET_ALL}\n")
        for idx, r in enumerate(results, 1):
            print(f"{Fore.CYAN}[{idx}] {r['ip']}{Style.RESET_ALL}")
            print(f"    Name: {Fore.YELLOW}{r['name']}{Style.RESET_ALL}")
            print(f"    RTSP URL: {Fore.WHITE}{r['rtsp_url']}{Style.RESET_ALL}\n")
        try:
            with open("NeighboursCameras_Results.txt", 'w', encoding='utf-8') as f:
                f.write("="*60 + "\nNEIGHBOURS CAMERAS\n" + "="*60 + "\n\n")
                for r in results:
                    f.write(f"IP: {r['ip']}\nName: {r['name']}\nRTSP URL: {r['rtsp_url']}\n" + "-"*60 + "\n\n")
            print(f"{Fore.GREEN}[✓] Saved to NeighboursCameras_Results.txt{Style.RESET_ALL}")
        except: pass
    else:
        print(f"{Fore.YELLOW}[!] No RTSP cameras found.{Style.RESET_ALL}")
    input(f"\n{Fore.CYAN}Press Enter to continue...{Style.RESET_ALL}")

# ── Menu & Main ────────────────────────
def print_menu():
    menu = f"""
{Fore.CYAN}{'═' * 48}{Style.RESET_ALL}
{Fore.YELLOW}{Style.BRIGHT}   ⚡ SELECT YOUR MISSION ⚡{Style.RESET_ALL}
{Fore.CYAN}{'═' * 48}{Style.RESET_ALL}
{Fore.GREEN}1.{Style.RESET_ALL} 🔍 Trace Route
{Fore.RED}2.{Style.RESET_ALL} ⚡ SUPER FAST SCAN (Camera Scanner)
{Fore.MAGENTA}3.{Style.RESET_ALL} 📷 Neighbours Camera Scanner
{Fore.YELLOW}4.{Style.RESET_ALL} 🚪 Exit
{Fore.CYAN}{'═' * 48}{Style.RESET_ALL}
"""
    print(menu)

def main():
    while True:
        clear_screen()
        print_banner()
        timestamp = datetime.now().strftime('%Y-%m-%d %I:%M:%S %p')
        print(f"{Fore.GREEN}[i] Time: {Fore.YELLOW}{timestamp}{Style.RESET_ALL}")
        gateway = get_default_gateway()
        local_ip = get_local_ip()
        print(f"{Fore.GREEN}[i] Local IP: {Fore.CYAN}{local_ip}{Style.RESET_ALL}  |  Gateway: {Fore.CYAN}{gateway}{Style.RESET_ALL}")
        print_menu()
        choice = input(f"{Fore.GREEN}Choice (1-4): {Style.RESET_ALL}").strip()
        if choice == '1':
            trace_route()
        elif choice == '2':
            super_fast_scan()
        elif choice == '3':
            neighbours_camera_scanner()
        elif choice == '4':
            print(f"\n{Fore.GREEN}[✓] Exiting... Stay elite, 𝓢𝓞𝓱𝓮𝓵 𝓘𝓫.{Style.RESET_ALL}\n")
            break
        else:
            print(f"{Fore.RED}[!] Invalid option.{Style.RESET_ALL}")
            time.sleep(0.8)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{Fore.YELLOW}[!] Interrupted by user.{Style.RESET_ALL}")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Fore.RED}[!] Fatal error: {e}{Style.RESET_ALL}")
        sys.exit(1)