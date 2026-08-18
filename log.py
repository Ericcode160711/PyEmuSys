import os
import time
import random

try:
    from colorama import Fore, Style, init
except ImportError:
    class _NoColor:
        def __getattr__(self, name):
            return ""
    Fore = Style = _NoColor()
    def init(autoreset=True):
        pass

init(autoreset=True)
level_colors = {
    '[OK]': Fore.GREEN,
    '[WARN]': Fore.YELLOW,
    '[ERROR]': Fore.RED,
}    

def start_log(level, message):
    # 只给级别标签上色，消息部分保持默认颜色
    color = level_colors.get(level, Fore.WHITE)
    print(f"{color}{level}{Style.RESET_ALL}: {message}")

def print_log():
    print("Booting from Volmome 1(/dev/sda1) ...")
    time.sleep(5)
    print("[ 0.004] Linux 7.1+rpt-rpi-v8 (Emulated) ")
    time.sleep(random.uniform(0.05, 0.5))
    print("[ 0.015] CPU: AMD Ryzen 9 9950X3D2 32-Core Processor (16 cores) @ 5.6 GHz(Emulated)")
    time.sleep(random.uniform(0.05, 0.5))
    print("[ 0.050] GPU: NVIDIA GeForce RTX 5090 (Emulated)")
    time.sleep(random.uniform(0.05, 0.5))
    print("[ 0.101] Switch to the virtual root filesystem... [ OK ]")
    time.sleep(random.uniform(0.05, 0.5))
    os.system('clear')
    start_log("[OK]", "Starting kwin.service ...")
    time.sleep(random.uniform(0.05, 0.5))
    start_log("[OK]", "Starting /usr/bin/volmome.service ...")
    time.sleep(random.uniform(0.05, 0.5))
    start_log("[OK]", "Starting /usr/bin/console.service ...")
    time.sleep(1)
    os.system('clear')