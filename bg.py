import os
import sys
class bg_c:
    # 使用 Ubuntu 终端配色：背景为 Ubuntu 紫色，用户名用绿色，主机名用橙色，路径用蓝色，提示符用白色
    # 使用 OSC 11 修改真实终端背景色；若终端不支持，则退回到 ANSI 颜色
    # 在程序运行期间应用真实终端背景；退出时恢复默认背景
    UBUNTU_BG_RGB = (48, 10, 36)  # 近似 Ubuntu 终端背景色 (#300a24)
    COLOR_USER = '\x1b[38;2;0;255;0m'     # 用户名：绿色
    COLOR_AT_HOST = '\x1b[38;2;255;199;0m' # @machine：橙色
    COLOR_DIR = '\x1b[38;2;85;170;255m'   # 目录：浅蓝
    COLOR_DOLLAR = '\x1b[38;2;255;255;255m' # $ 符号：白色
    RESET_ALL = '\x1b[0m'


    def _osc_bg_set(r, g, b):
        # OSC 11：设置终端背景色（兼容支持 OSC 11 的终端）
        # 语法：ESC ] 11 ; rgb:rr/gg/bb ST
        return f'\x1b]11;rgb:{r:02x}/{g:02x}/{b:02x}\x1b\\'


    def _osc_bg_reset():
        # OSC 111：恢复终端默认背景色
        return '\x1b]111\x1b\\'


    def _apply_ubuntu_bg():
        # 仅在 TTY 下尝试；否则退回为 ANSI 着色
        if os.environ.get('TERM', '') and sys.stdout.isatty():
            try:
                print(bg_c._osc_bg_set(*bg_c.UBUNTU_BG_RGB), end='', flush=True)
                return True
            except Exception:
                pass
        return False


    def _restore_terminal_bg():
        try:
            if sys.stdout.isatty():
                print(bg_c._osc_bg_reset(), end='', flush=True)
                print('\x1b[2J\x1b[H', end='', flush=True)
        except Exception:
            try:
                print(bg_c.RESET_ALL + '\x1b[2J\x1b[H', end='', flush=True)
            except Exception:
                pass