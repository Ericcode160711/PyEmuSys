import sys
import getpass
import warnings
import os
import random
import time
from pathlib import Path
try:
    from colorama import Fore, Style, init
except ImportError:
    class _NoColor:
        def __getattr__(self, name):
            return ""
    Fore = Style = _NoColor()
    def init(autoreset=True):
        pass
import edit_config
import command_line_prompt
import bg

# 函数定义
def start_log(level, message):
    # 只给级别标签上色，消息部分保持默认颜色
    color = level_colors.get(level, Fore.WHITE)
    print(f"{color}{level}{Style.RESET_ALL}: {message}")

# 初始化设置
init(autoreset=True)
level_colors = {
    '[OK]': Fore.GREEN,
    '[WARN]': Fore.YELLOW,
    '[ERROR]': Fore.RED,
}
script_path = Path(__file__).resolve()
# 模拟系统使用的本地配置目录
target = script_path.parent / ".sys_boot_file"
target_config = script_path.parent / ".sys_boot_file" / "config"
config_file = target_config / "config.json"
run_num_file = target_config / "run_nf.txt"
# 创建必要目录和文件
target.mkdir(parents=True, exist_ok=True)
target_config.mkdir(parents=True, exist_ok=True)
config_file.touch(exist_ok=True)
run_num_file.touch(exist_ok=True)
root = target
config_dir = target_config
config_file = config_dir / "config.json"
# 读取配置文件并判断是否为空
edit_config.open_config_file()
warnings.filterwarnings("ignore", category=getpass.GetPassWarning)

# 启动模拟系统(跑服务启动代码)
print("Booting from Volmome 1(/dev/sda1) ...")
time.sleep(5)
print("[ 0.004] Linux 7.1+rpt-rpi-v8 (Emulated) ")
time.sleep(random.uniform(0.5, 1.5))
print("[ 0.015] CPU: AMD Ryzen 9 9950X3D2 32-Core Processor (16 cores) @ 5.6 GHz(Emulated)")
time.sleep(random.uniform(0.5, 1.5))
print("[ 0.050] GPU: NVIDIA GeForce RTX 5090 (Emulated)")
time.sleep(random.uniform(0.5, 1.5))
print("[ 0.101] Switch to the virtual root filesystem... [ OK ]")
time.sleep(random.uniform(0.5, 1.5))
os.system('clear')
start_log("[OK]", "Starting kwin.service ...")
time.sleep(random.uniform(0.5, 1.5))
start_log("[OK]", "Starting /usr/bin/volmome.service ...")
time.sleep(random.uniform(0.5, 1.5))
start_log("[OK]", "Starting /usr/bin/console.service ...")
time.sleep(1)
os.system('clear')

# 设置账户
edit_config.read_config()
if edit_config.user == "" and edit_config.passwd == "":
    # 如果未检测到已保存的用户密码，则要求用户输入并保存
    print("No user and password found. Please set them up.")
    edit_config.user = getpass.getpass("Enter username: ")
    edit_config.passwd = getpass.getpass("Enter password: ")
    edit_config.machine = input("Enter machine name: ")
    edit_config.write_config(edit_config.user, edit_config.passwd, edit_config.machine)
    print("User and password have been set.")
else:
    user = getpass.getpass("Enter username: ")
    passwd = getpass.getpass("Enter password: ")
    machine = edit_config.machine
    if user == edit_config.user and passwd == edit_config.passwd:
        print("Login successful!")
    else:
        # 如果第一次登录失败，给用户最多两次重试机会
        for i in range(0,2):
            print("Login failed! Please check your username and password.")
            user = getpass.getpass("Enter username: ")
            passwd = getpass.getpass("Enter password: ")
            if user == edit_config.user and passwd == edit_config.passwd:
                print("Login successful!")
                break
            elif i == 1:
                print("Login failed! Exiting...")
                sys.exit(1)
os.system('clear')

dir_path = "~"

bg.bg_c._apply_ubuntu_bg()
try:
    while True:
        # 组成带颜色的提示符；背景使用真实终端背景色（OSC 11），前景仍用 ANSI 颜色
        prompt = (
            f"{bg.bg_c.COLOR_USER}{user}{bg.bg_c.RESET_ALL}"
            f"{bg.bg_c.COLOR_AT_HOST}@{machine}{bg.bg_c.RESET_ALL}"
            f"{bg.bg_c.COLOR_DIR}:{dir_path}{bg.bg_c.RESET_ALL}"
            f"{bg.bg_c.COLOR_DOLLAR}$ {bg.bg_c.RESET_ALL}"
        )
        input(prompt)
        time.sleep(0.5)
except KeyboardInterrupt:
    pass
finally:
    bg.bg_c._restore_terminal_bg()
 