#!/usr/bin/env python3
"""初日の出アスキーアート (Windows / Linux 対応、標準ライブラリのみ)

使い方:
  python sunrise.py              アニメーション再生 (任意のキーで終了)
  python sunrise.py --once       日の出後の1枚だけ表示
  python sunrise.py --no-color   色なし (文字だけ)
  python sunrise.py --256        256色モード (色がおかしい場合)
  python sunrise.py --time 20    日の出にかける時間を20秒にする
"""
import argparse
import colorsys
import contextlib
import math
import os
import random
import shutil
import sys
import time
import unicodedata
import datetime

n_year = datetime.date.today().year

MESSAGE = f"  {n_year}年　新年あけましておめでとうございます！  "


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def palette(stops, t):
    """stops = [(位置, 色), ...] を補間する"""
    if t <= stops[0][0]:
        return stops[0][1]
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            return mix(c0, c1, (t - p0) / (p1 - p0))
    return stops[-1][1]


SKY_TOP = [(0, (5, 8, 30)), (0.5, (40, 35, 90)), (1, (90, 150, 220))]
SKY_LOW = [(0, (15, 20, 50)), (0.35, (170, 60, 90)),
           (0.65, (250, 130, 60)), (1, (255, 215, 150))]
SEA = [(0, (5, 10, 28)), (0.5, (45, 35, 75)), (1, (35, 90, 140))]
SUN = [(0, (210, 40, 20)), (0.6, (255, 120, 30)), (1, (255, 235, 140))]


def render(width, height, progress, frame, stars):
    """1フレームを (文字, 文字色, 背景色) の2次元リストで返す"""
    horizon = int(height * 0.7)
    cx = width // 2
    ry = max(2.0, min(height * 0.17, width / 10))
    rx = ry * 2  # 文字は縦長なので横を2倍にする
    ease = progress * progress * (3 - 2 * progress)
    peak = int(horizon * 0.52)          # 富士山の高さ
    mx = int(width * 0.3)               # 富士山の中心
    sx = int(width * 0.66)              # 太陽の中心
    start_y = horizon + ry + 1
    end_y = horizon * 0.34
    sy = start_y + (end_y - start_y) * ease

    top = palette(SKY_TOP, progress)
    low = palette(SKY_LOW, progress)
    sun_color = palette(SUN, progress)
    sea = palette(SEA, progress)

    screen = []
    for y in range(height):
        row = []
        for x in range(width):
            if y < horizon:
                bg = mix(top, low, (y / max(1, horizon - 1)) ** 1.6)
                ch, fg = " ", bg
                # 星
                if (x, y) in stars and progress < 0.45:
                    ch = "*" if (x + frame // 3) % 11 == 0 else "."
                    fg = mix((255, 255, 255), bg, progress / 0.45)
                # 太陽と光
                d = math.hypot((x - sx) / rx, (y - sy) / ry)
                if d <= 1:
                    ch, fg = "@", sun_color
                    bg = mix(sun_color, (255, 255, 255), 0.25 * (1 - d))
                elif d < 2.6:
                    bg = mix(bg, sun_color, 0.45 * ((2.6 - d) / 1.6) ** 2)
                    angle = math.atan2((y - sy) * 2, x - sx)
                    if progress > 0.3 and 1.3 < d < 2.1 \
                            and math.cos(angle * 12 + frame * 0.25) > 0.93:
                        deg = math.degrees(angle) % 180
                        ch = "-/|\\"[int((deg + 22.5) // 45) % 4]
                        # 画面はy軸が下向きなので斜線を入れ替える
                        ch = {"/": "\\", "\\": "/"}.get(ch, ch)
                        fg = sun_color
                # 富士山
                h = horizon - y                  # 水平線からの高さ
                if 0 < h <= peak:
                    k = 1 - h / peak             # 山頂0 → ふもと1
                    half = peak * 0.35 + (k ** 1.6) * peak * 2.6
                    dx = x - mx
                    if abs(dx) <= half:
                        snow_line = peak * 0.68 + 1.3 * math.sin(dx * 0.9)
                        if h > snow_line:
                            ch = "^"
                            fg = (255, 255, 255)
                            bg = mix((120, 130, 160), (240, 225, 225), progress)
                        else:
                            ch = "#"
                            bg = mix((8, 10, 25), (55, 60, 105), progress)
                            fg = mix(bg, (170, 180, 220), 0.35)
                        if abs(dx) > half - 1:
                            ch = "/" if dx < 0 else "\\"
                            fg = mix((90, 100, 140), (255, 190, 150), progress)
            else:
                depth = (y - horizon) / max(1, height - horizon)
                bg = mix(mix(sea, low, 0.35 * (1 - depth)), (0, 0, 15), depth * 0.5)
                wave = math.sin(x * 0.45 + y * 2.1 - frame * 0.35)
                ch = "~" if wave > 0.45 else ("-" if y == horizon else " ")
                fg = mix(bg, (220, 230, 255), 0.35)
                # 海に映る光の道
                spread = rx * (0.5 + depth) + math.sin(y * 1.7 + frame * 0.4) * 2
                if sy < horizon + ry and abs(x - sx) < spread and wave > -0.3:
                    ch = "="
                    fg = sun_color
                    bg = mix(bg, sun_color, 0.2)
            row.append((ch, fg, bg))
        screen.append(row)
    return screen


def text_width(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def rainbow(position, frame):
    """文字位置と時間から虹色を作る (色が左から右へ流れる)"""
    hue = (position * 0.03 - frame * 0.03) % 1.0
    return tuple(int(v * 255) for v in colorsys.hsv_to_rgb(hue, 0.85, 1.0))


def put_message(screen, message, frame):
    """全角文字の幅を考慮して、空の上部中央に文字を置く"""
    width = len(screen[0])
    x = (width - text_width(message)) // 2
    if x < 0:
        return
    for c in message:
        _, _, bg = screen[1][x]
        # 空が明るくても読めるように背景を暗めにする
        bg = mix(bg, (0, 0, 20), 0.55)
        screen[1][x] = (c, rainbow(x, frame), bg)
        x += 1
        if text_width(c) == 2:
            screen[1][x] = ("", bg, bg)  # 全角の2マス目は出力しない
            x += 1


def put_hint(screen):
    """画面の一番下に終了方法を表示する"""
    text = "  任意のキーを押して終了  "
    x = (len(screen[0]) - text_width(text)) // 2
    for c in text:
        screen[-1][x] = (c, (255, 255, 255), (0, 0, 20))
        x += 1
        if text_width(c) == 2:
            screen[-1][x] = ("", (0, 0, 20), (0, 0, 20))
            x += 1


def color_code(rgb, layer, use256):
    if use256:
        r, g, b = (round(v / 255 * 5) for v in rgb)
        return f"\x1b[{layer};5;{16 + 36 * r + 6 * g + b}m"
    return f"\x1b[{layer};2;{rgb[0]};{rgb[1]};{rgb[2]}m"


def to_text(screen, color, use256):
    lines = []
    for row in screen:
        if not color:
            lines.append("".join(c[0] for c in row))
            continue
        out, last = [], None
        for ch, fg, bg in row:
            code = color_code(fg, 38, use256) + color_code(bg, 48, use256)
            if code != last:
                out.append(code)
                last = code
            out.append(ch)
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def enable_ansi():
    """WindowsのコンソールでANSIエスケープシーケンスを有効にする"""
    if os.name != "nt":
        return True
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.windll.kernel32
    kernel32.GetStdHandle.restype = wintypes.HANDLE
    handle = wintypes.HANDLE(kernel32.GetStdHandle(-11))
    mode = wintypes.DWORD()
    if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        return False
    return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))


@contextlib.contextmanager
def key_watcher():
    """「キーが押されたか」を待たずに調べる関数を用意する"""
    if os.name == "nt":
        import msvcrt

        def pressed():
            if not msvcrt.kbhit():
                return False
            while msvcrt.kbhit():       # 残った入力は読み捨てる
                msvcrt.getwch()
            return True

        yield pressed
    elif not sys.stdin.isatty():
        yield lambda: False             # キー入力できない場合は Ctrl+C で終了
    else:
        import select
        import termios
        import tty
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)           # Enterなしで1文字ずつ受け取る
            yield lambda: bool(select.select([fd], [], [], 0)[0])
        finally:
            termios.tcflush(fd, termios.TCIFLUSH)  # 押したキーを残さない
            termios.tcsetattr(fd, termios.TCSADRAIN, old)


def main():
    parser = argparse.ArgumentParser(description="初日の出アスキーアート")
    parser.add_argument("--once", action="store_true", help="1枚だけ表示")
    parser.add_argument("--no-color", action="store_true", help="色なし")
    parser.add_argument("--256", dest="use256", action="store_true", help="256色")
    parser.add_argument("--time", type=float, default=12, help="日の出の秒数")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    tty = sys.stdout.isatty()
    ansi = tty and enable_ansi()
    color = ansi and not args.no_color
    animate = ansi and not args.once

    rng = random.Random(2027)
    stars = {(rng.randrange(500), rng.randrange(150)) for _ in range(1500)}

    def frame_text(progress, frame, hint=False):
        size = shutil.get_terminal_size((80, 24))
        width = max(40, min(size.columns - 1, 200))
        height = max(16, min(size.lines - 1, 60))
        screen = render(width, height, progress, frame, stars)
        if progress >= 0.85:
            put_message(screen, MESSAGE, frame)
        if hint:
            put_hint(screen)
        return to_text(screen, color, args.use256)

    if not animate:
        print(frame_text(1.0, 0))
        return

    fps = 15
    duration = max(1.0, args.time)
    try:
        # 代替画面に切り替え、カーソルを隠し、折り返しを無効化
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        start = time.monotonic()
        frame = 0
        with key_watcher() as pressed:
            while not pressed():
                progress = min(1.0, (time.monotonic() - start) / duration)
                sys.stdout.write(
                    "\x1b[H" + frame_text(progress, frame, hint=True))
                sys.stdout.flush()
                frame += 1
                time.sleep(1 / fps)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
    # 終了後も最後の景色を残す
    print(frame_text(1.0, 0))


if __name__ == "__main__":
    main()