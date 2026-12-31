"use strict";
const today = new Date();
const year = today.getFullYear();

// 独自ドメインなどで自動判定できない場合は、ここにリポジトリのURLを書く
const REPO_URL = "";
const MESSAGE = `  ${year}年　新年あけましておめでとうございます！  `;
const DURATION = 12; // 日の出にかける秒数
const FPS = 15;

function repoUrl() {
    if (REPO_URL) return REPO_URL;
    const host = location.hostname;
    if (!host.endsWith(".github.io")) return "";
    const user = host.slice(0, -".github.io".length);
    const first = location.pathname.split("/")[1];
    const repo = first && !first.endsWith(".html") ? first : host;
    return `https://github.com/${user}/${repo}`;
}

const clamp = (t) => Math.max(0, Math.min(1, t));
const mix = (a, b, t) => a.map((x, i) => Math.trunc(x + (b[i] - x) * clamp(t)));
const rgb = (c) => `rgb(${c[0]},${c[1]},${c[2]})`;

function palette(stops, t) {
    if (t <= stops[0][0]) return stops[0][1];
    for (let i = 1; i < stops.length; i++) {
        const [p0, c0] = stops[i - 1],
            [p1, c1] = stops[i];
        if (t <= p1) return mix(c0, c1, (t - p0) / (p1 - p0));
    }
    return stops[stops.length - 1][1];
}

const SKY_TOP = [
    [0, [5, 8, 30]],
    [0.5, [40, 35, 90]],
    [1, [90, 150, 220]],
];
const SKY_LOW = [
    [0, [15, 20, 50]],
    [0.35, [170, 60, 90]],
    [0.65, [250, 130, 60]],
    [1, [255, 215, 150]],
];
const SEA = [
    [0, [5, 10, 28]],
    [0.5, [45, 35, 75]],
    [1, [35, 90, 140]],
];
const SUN = [
    [0, [210, 40, 20]],
    [0.6, [255, 120, 30]],
    [1, [255, 235, 140]],
];

const stars = new Set();
for (let i = 0; i < 1500; i++) {
    stars.add(
        `${Math.floor(Math.random() * 500)},${Math.floor(Math.random() * 150)}`,
    );
}

// sunrise.py の render() と同じ描き方
function render(width, height, progress, frame) {
    const horizon = Math.floor(height * 0.7);
    const ry = Math.max(2, Math.min(height * 0.17, width / 10));
    const rx = ry * 2;
    const ease = progress * progress * (3 - 2 * progress);
    const peak = Math.floor(horizon * 0.52);
    const mx = Math.floor(width * 0.3);
    const sx = Math.floor(width * 0.66);
    const startY = horizon + ry + 1;
    const sy = startY + (horizon * 0.34 - startY) * ease;
    const top = palette(SKY_TOP, progress),
        low = palette(SKY_LOW, progress);
    const sun = palette(SUN, progress),
        sea = palette(SEA, progress);
    const screen = [];

    for (let y = 0; y < height; y++) {
        const row = [];
        for (let x = 0; x < width; x++) {
            let ch = " ",
                fg,
                bg;
            if (y < horizon) {
                bg = mix(top, low, (y / Math.max(1, horizon - 1)) ** 1.6);
                fg = bg;
                if (progress < 0.45 && stars.has(`${x},${y}`)) {
                    ch = (x + Math.floor(frame / 3)) % 11 === 0 ? "*" : ".";
                    fg = mix([255, 255, 255], bg, progress / 0.45);
                }
                const d = Math.hypot((x - sx) / rx, (y - sy) / ry);
                if (d <= 1) {
                    ch = "@";
                    fg = sun;
                    bg = mix(sun, [255, 255, 255], 0.25 * (1 - d));
                } else if (d < 2.6) {
                    bg = mix(bg, sun, 0.45 * ((2.6 - d) / 1.6) ** 2);
                    const angle = Math.atan2((y - sy) * 2, x - sx);
                    if (
                        progress > 0.3 &&
                        d > 1.3 &&
                        d < 2.1 &&
                        Math.cos(angle * 12 + frame * 0.25) > 0.93
                    ) {
                        const deg =
                            ((((angle * 180) / Math.PI) % 180) + 180) % 180;
                        ch = "-\\|/"[Math.floor((deg + 22.5) / 45) % 4];
                        fg = sun;
                    }
                }
                const h = horizon - y;
                if (h > 0 && h <= peak) {
                    const k = 1 - h / peak;
                    const half = peak * 0.35 + k ** 1.6 * peak * 2.6;
                    const dx = x - mx;
                    if (Math.abs(dx) <= half) {
                        if (h > peak * 0.68 + 1.3 * Math.sin(dx * 0.9)) {
                            ch = "^";
                            fg = [255, 255, 255];
                            bg = mix(
                                [120, 130, 160],
                                [240, 225, 225],
                                progress,
                            );
                        } else {
                            ch = "#";
                            bg = mix([8, 10, 25], [55, 60, 105], progress);
                            fg = mix(bg, [170, 180, 220], 0.35);
                        }
                        if (Math.abs(dx) > half - 1) {
                            ch = dx < 0 ? "/" : "\\";
                            fg = mix([90, 100, 140], [255, 190, 150], progress);
                        }
                    }
                }
            } else {
                const depth = (y - horizon) / Math.max(1, height - horizon);
                bg = mix(
                    mix(sea, low, 0.35 * (1 - depth)),
                    [0, 0, 15],
                    depth * 0.5,
                );
                const wave = Math.sin(x * 0.45 + y * 2.1 - frame * 0.35);
                ch = wave > 0.45 ? "~" : y === horizon ? "-" : " ";
                fg = mix(bg, [220, 230, 255], 0.35);
                const spread =
                    rx * (0.5 + depth) + Math.sin(y * 1.7 + frame * 0.4) * 2;
                if (
                    sy < horizon + ry &&
                    Math.abs(x - sx) < spread &&
                    wave > -0.3
                ) {
                    ch = "=";
                    fg = sun;
                    bg = mix(bg, sun, 0.2);
                }
            }
            row.push([ch, fg, bg]);
        }
        screen.push(row);
    }
    return screen;
}

const canvas = document.getElementById("screen");
const ctx = canvas.getContext("2d");
const menu = document.getElementById("menu");
const link = document.getElementById("repo");
const url = repoUrl();
if (url) link.href = url;
else link.hidden = true;

let cols, rows, cellW, cellH;
function resize() {
    const w = window.innerWidth,
        h = window.innerHeight;
    const ratio = window.devicePixelRatio || 1;
    cellW = Math.max(7, Math.min(14, w / 80));
    cellH = cellW * 2;
    cols = Math.ceil(w / cellW);
    rows = Math.max(16, Math.ceil(h / cellH));
    cellH = h / rows;
    canvas.width = w * ratio;
    canvas.height = h * ratio;
    canvas.style.width = w + "px";
    canvas.style.height = h + "px";
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
}

// 虹色の流れる文章 (画面の幅に収まる大きさにする)
function drawMessage(frame) {
    const w = window.innerWidth;
    let size = Math.min(36, cellH * 1.6);
    ctx.font = `bold ${size}px monospace`;
    size *= Math.min(1, (w - 16) / ctx.measureText(MESSAGE).width);
    ctx.font = `bold ${size}px monospace`;
    const total = ctx.measureText(MESSAGE).width;
    const y = window.innerHeight * 0.1;
    let x = (w - total) / 2;
    ctx.fillStyle = "rgba(0,0,20,0.55)";
    ctx.fillRect(x - 8, y - size * 0.8, total + 16, size * 1.6);
    ctx.textAlign = "left";
    [...MESSAGE].forEach((c, i) => {
        const hue = (((i * 0.06 - frame * 0.03) % 1) + 1) % 1;
        ctx.fillStyle = `hsl(${hue * 360}, 100%, 65%)`;
        ctx.fillText(c, x, y);
        x += ctx.measureText(c).width;
    });
}

function draw(progress, frame) {
    const screen = render(cols, rows, progress, frame);
    ctx.textBaseline = "middle";
    ctx.textAlign = "center";
    ctx.font = `${cellW * 1.6}px monospace`;
    screen.forEach((row, y) =>
        row.forEach(([ch, fg, bg], x) => {
            ctx.fillStyle = rgb(bg);
            ctx.fillRect(x * cellW, y * cellH, cellW + 1, cellH + 1);
            if (ch !== " ") {
                ctx.fillStyle = rgb(fg);
                ctx.fillText(ch, (x + 0.5) * cellW, (y + 0.5) * cellH);
            }
        }),
    );
    if (progress >= 0.85) drawMessage(frame);
}

let start = null,
    last = 0,
    frame = 0;
function loop(now) {
    requestAnimationFrame(loop);
    if (start === null) start = now;
    if (now - last < 1000 / FPS) return;
    last = now;
    const progress = clamp((now - start) / 1000 / DURATION);
    draw(progress, frame++);
    menu.hidden = progress < 1; // 最後まで再生したらリンクを表示
}

document.getElementById("replay").addEventListener("click", () => {
    start = null;
    menu.hidden = true;
});
window.addEventListener("resize", resize);
resize();
requestAnimationFrame(loop);
