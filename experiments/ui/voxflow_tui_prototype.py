"""VoxFlow terminal arayüzü prototipi (docs/voxflow-ui-reference*.png'ye göre).

Bu dosya **ürün kodu değildir**; yalnızca görünümü denemek içindir. Mikrofon okumaz:
ses seviyesi (0..1) `fake_level()` ile üretilir. Gerçek seviye `AudioCapture`
portuna eklendiğinde `render_frame(level=...)` aynen kullanılabilir.

Çalıştırma:
    uv run python experiments/ui/voxflow_tui_prototype.py            # 12 sn animasyon
    uv run python experiments/ui/voxflow_tui_prototype.py --mode net  # ses ağı
    uv run python experiments/ui/voxflow_tui_prototype.py --mode tree --zoom 2 --select nlu
    uv run python experiments/ui/voxflow_tui_prototype.py --snapshot  # tek kare, Live yok

Bağımlılık: yalnızca `rich` (`uv sync --extra ui`). Braille tuval burada elle yazıldı;
ekip `plotille`'i onaylarsa onunla değiştirilebilir.
"""

from __future__ import annotations

import argparse
import math
import random
import sys
import time
from dataclasses import dataclass

import flow_tree
from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

# --- Renkler: referans görseldeki cyan/teal + amber vurgu ------------------------------
CYAN = "#2ee6d6"
CYAN_DIM = "#1a8f86"
AMBER = "#f5b700"
GREEN = "#3ddc84"
RED = "#ff4d6d"
PINK_SOFT = (255, 170, 196)  # sessize yakın: soluk pembe
RED_HOT = (255, 32, 64)  # baskın ses: parlak kırmızı
FG = "#e6f1f0"
DIM = "#5b6b6a"

STAGES = ("SES", "METİN", "DOĞRULAMA", "EYLEM")

# --- Sahte ses seviyesi ------------------------------------------------------------------


def fake_level(t: float, seed: int = 7) -> float:
    """0..1 arası konuşma benzeri seviye: yavaş dalga + hece benzeri sıçramalar."""
    rnd = random.Random(seed + int(t * 8))  # noqa: S311 - görsel prototip, kripto değil
    slow = 0.35 + 0.25 * math.sin(t * 1.3)
    syllable = 0.35 * max(0.0, math.sin(t * 9.0)) * rnd.random()
    pause = 0.15 if int(t) % 5 == 4 else 1.0  # her 5 saniyede kısa duraklama
    return max(0.0, min(1.0, (slow + syllable) * pause))


def level_color(level: float, dim: float = 1.0) -> str:
    """0..1 seviyeyi soluk pembeden parlak kırmızıya taşır; `dim` ile çizgiler soluklaşır."""
    t = max(0.0, min(1.0, level))
    r, g, b = (int((a + (b_ - a) * t) * dim) for a, b_ in zip(PINK_SOFT, RED_HOT, strict=True))
    return f"#{r:02x}{g:02x}{b:02x}"


# --- Braille tuval -----------------------------------------------------------------------

_BRAILLE_DOTS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))


class BrailleCanvas:
    """Her karakter 2x4 nokta. Koordinatlar nokta cinsinden (genişlik*2, yükseklik*4)."""

    def __init__(self, cols: int, rows: int) -> None:
        self.cols, self.rows = cols, rows
        self.cells = [[0] * cols for _ in range(rows)]
        self.colors: dict[tuple[int, int], str] = {}

    @property
    def width(self) -> int:
        return self.cols * 2

    @property
    def height(self) -> int:
        return self.rows * 4

    def point(self, x: float, y: float, color: str) -> None:
        xi, yi = int(round(x)), int(round(y))
        if not (0 <= xi < self.width and 0 <= yi < self.height):
            return
        c, r = xi // 2, yi // 4
        self.cells[r][c] |= _BRAILLE_DOTS[yi % 4][xi % 2]
        self.colors[(r, c)] = color

    def line(self, x0: float, y0: float, x1: float, y1: float, color: str) -> None:
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(steps + 1):
            t = i / steps
            self.point(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, color)

    def render(self) -> Text:
        out = Text()
        for r in range(self.rows):
            for c in range(self.cols):
                bits = self.cells[r][c]
                out.append(chr(0x2800 + bits) if bits else " ", style=self.colors.get((r, c), ""))
            if r < self.rows - 1:
                out.append("\n")
        return out


# --- Merkez görselleştirmeler ------------------------------------------------------------


def waveform(level: float, cols: int, rows: int, t: float) -> Text:
    """Referans görseldeki simetrik dalga: ortada yüksek, kenarlarda sönen çubuklar."""
    canvas = BrailleCanvas(cols, rows)
    cx, cy = canvas.width / 2, canvas.height / 2
    radius = min(cx, cy) - 1
    # halkalar: dıştaki soluk, içteki seviyeyle parlar
    for ring_scale in (0.55, 0.75, 0.95):
        r = radius * ring_scale
        color = level_color(level, dim=0.45 if ring_scale > 0.8 else 0.55 + 0.45 * level)
        for k in range(int(r * 6)):
            a = k / (r * 6) * math.tau
            canvas.point(cx + r * math.cos(a), cy + r * math.sin(a), color)
    # çubuklar: merkez parlak, kenarlar soluk; tümü pembe→kırmızı
    n_bars = canvas.width // 3
    for i in range(n_bars):
        x = 1 + i * 3
        dist = abs(x - cx) / cx  # 0 merkez, 1 kenar
        envelope = math.exp(-((dist * 2.2) ** 2))
        wiggle = 0.6 + 0.4 * math.sin(t * 7 + i * 0.9)
        h = level * envelope * wiggle * (canvas.height / 2 - 1)
        color = level_color(level, dim=0.6 + 0.4 * envelope)
        canvas.line(x, cy - h, x, cy + h, color)
    return canvas.render()


@dataclass(frozen=True)
class Node:
    angle: float
    dist: float
    links: tuple[int, ...]


def _make_nodes(n: int, seed: int = 3) -> list[Node]:
    rnd = random.Random(seed)  # noqa: S311
    nodes: list[Node] = []
    for i in range(n):
        links = tuple(sorted({rnd.randrange(n) for _ in range(2)} - {i}))
        nodes.append(Node(rnd.random() * math.tau, 0.2 + rnd.random() * 0.8, links))
    return nodes


_NODES = _make_nodes(42)


def network(level: float, cols: int, rows: int, t: float) -> Text:
    """Ses ağı: seviye yükseldikçe düğümler merkezden dışa açılır, çizgiler parlar."""
    canvas = BrailleCanvas(cols, rows)
    cx, cy = canvas.width / 2, canvas.height / 2
    spread = 0.15 + 0.85 * level
    visible = max(6, int(len(_NODES) * (0.3 + 0.7 * level)))
    pos: list[tuple[float, float]] = []
    for i, nd in enumerate(_NODES):
        a = nd.angle + t * 0.15 * (1 if i % 2 else -1)
        r = nd.dist * spread
        pos.append((cx + math.cos(a) * r * (cx - 1), cy + math.sin(a) * r * (cy - 1)))
    link_color = level_color(level, dim=0.55 + 0.45 * level)
    node_color = level_color(level)
    for i in range(visible):
        for j in _NODES[i].links:
            if j < visible:
                canvas.line(*pos[i], *pos[j], link_color)
    for i in range(visible):
        x, y = pos[i]
        canvas.point(x, y, AMBER if i % 9 == 0 else node_color)
        if level > 0.6:
            canvas.point(x + 1, y, node_color)
    return canvas.render()


# --- Çerçeve parçaları --------------------------------------------------------------------
# Tasarım kuralları: tek vurgu rengi (CYAN), anlam renkleri (GREEN/AMBER/RED) yalnızca durum
# için, ikincil metin DIM. Emoji yok (Windows konsolunda genişlik bozuyor); yalnızca
# kutu çizgisi ve temel semboller. Odaktaki panel vurgulu çerçeve, diğerleri soluk.

APP_VERSION = "0.1.0"
BORDER = DIM
BORDER_FOCUS = CYAN
BOX = box.ROUNDED

COMPONENTS = (("ASR", "faster-whisper:small"), ("NLU", "rule_based"), ("TTS", "pyttsx3"))
HISTORY = (
    ("14:02", "Firefox'u aç", "success"),
    ("14:01", "yarına toplantı ekle", "success"),
    ("13:58", "sistemi kapat", "unsupported"),
    ("13:55", "not al: süt al", "success"),
    ("13:51", "hava nasıl", "unknown"),
)
STATUS_GLYPH = {
    "success": ("●", GREEN, "Başarılı"),
    "error": ("●", RED, "Hata"),
    "unsupported": ("●", AMBER, "İzinsiz"),
    "unknown": ("○", DIM, "Anlaşılmadı"),
    "cancelled": ("○", DIM, "İptal"),
}
KEYS = (
    ("Enter", "kaydı başlat/bitir"),
    ("Esc", "iptal"),
    ("M", "görünüm"),
    ("H", "geçmiş"),
    ("Q", "çık"),
)


def _title(text: str, focused: bool = False) -> Text:
    return Text(f" {text} ", style=f"bold {CYAN if focused else FG}")


def _panel(body: object, title: str, focused: bool = False, **kw: object) -> Panel:
    return Panel(
        body,
        title=_title(title, focused),
        title_align="left",
        border_style=BORDER_FOCUS if focused else BORDER,
        box=BOX,
        padding=kw.pop("padding", (0, 1)),
        **kw,
    )


def header(mic_on: bool, t: float) -> Table:
    bar = Table.grid(expand=True, padding=(0, 1))
    bar.add_column(justify="left")
    bar.add_column(justify="right")
    left = Text.assemble(
        (" VOXFLOW ", f"bold {FG} on {CYAN_DIM}"),
        (f" v{APP_VERSION}", DIM),
        ("   yerel işleme · çevrimdışı", FG),
    )
    mic = ("● MİK dahili", GREEN) if mic_on else ("○ MİK kapalı", DIM)
    clock = time.strftime("%H:%M:%S")
    right = Text.assemble(mic, ("   ", ""), (f"kayıt {t:4.1f}s", DIM), ("   ", ""), (clock, DIM))
    bar.add_row(left, right)
    return bar


def commands_panel() -> Panel:
    tbl = Table.grid(padding=(0, 1))
    tbl.add_column(style=CYAN, justify="right", width=2)
    tbl.add_column(style=FG, no_wrap=True)
    tbl.add_column(style=DIM, no_wrap=True)
    rows = (
        ("1", "Uygulama aç", "open_app"),
        ("2", "Site aç", "open_website"),
        ("3", "Not oluştur", "create_note"),
        ("4", "Görev ekle", "create_task"),
        ("5", "Görevleri listele", "list_tasks"),
        ("6", "Geçmişi göster", "show_history"),
    )
    for k, label, intent in rows:
        tbl.add_row(k, label, intent)
    comp = Table.grid(padding=(0, 1))
    comp.add_column(style=DIM, width=4)
    comp.add_column(style=FG, no_wrap=True)
    comp.add_column(style=GREEN, justify="right")
    for name, impl in COMPONENTS:
        comp.add_row(name, impl, "hazır")
    body = Group(tbl, Text(""), Text("BİLEŞENLER", style=f"bold {DIM}"), comp)
    return _panel(body, "KOMUTLAR")


def stage_table(level: float, t: float) -> Table:
    """SES → METİN → DOĞRULAMA → EYLEM; her aşama bekliyor / çalışıyor / tamam."""
    phase = (t % 8.0) / 8.0  # 8 sn'lik sahte döngü
    active = min(3, int(phase * 4))
    details = (
        f"seviye {level:4.2f}  16 kHz mono",
        '"Firefox\'u aç"  güven 0.94',
        "allowlist ✓ firefox",
        "subprocess firefox  kod 0",
    )
    timings = ("1.8 s", "412 ms", "3 ms", "96 ms")
    tbl = Table.grid(expand=True, padding=(0, 1))
    tbl.add_column(width=2, justify="center")
    tbl.add_column(width=11, style=f"bold {FG}")
    tbl.add_column(ratio=1, style=FG, no_wrap=True)
    tbl.add_column(width=7, justify="right", style=DIM)
    for i, name in enumerate(STAGES):
        if i < active:
            glyph, style, timing = "✓", GREEN, timings[i]
        elif i == active:
            spin = "◐◓◑◒"[int(t * 6) % 4]
            glyph, style, timing = spin, AMBER, "…"
        else:
            glyph, style, timing = "·", DIM, ""
        detail = Text(details[i], style=FG if i <= active else DIM)
        tbl.add_row(
            Text(glyph, style=style), Text(name, style=style if i == active else FG), detail, timing
        )
    return tbl


def last_action_panel(status: str) -> Panel:
    glyph, color, label = STATUS_GLYPH[status]
    tbl = Table.grid(padding=(0, 1))
    tbl.add_column(style=DIM, width=7)
    tbl.add_column(style=FG)
    tbl.add_row("Duyulan", '"Firefox\'u aç"')
    tbl.add_row("Niyet", "open_app  {app: firefox}")
    tbl.add_row("Durum", Text.assemble((glyph + " ", color), (label, color)))
    tbl.add_row("Yanıt", "İzinli uygulama açıldı.")
    return _panel(tbl, "SON İŞLEM", focused=True)


def detail_panel(node_id: str) -> Panel:
    node = flow_tree.BY_ID[node_id]
    tbl = Table.grid(padding=(0, 1))
    tbl.add_column(style=DIM, width=10)
    tbl.add_column(style=FG)
    tbl.add_row("Düğüm", Text(node.label, style=f"bold {flow_tree.KIND_STYLE[node.kind]}"))
    tbl.add_row("Tür", node.kind)
    tbl.add_row("Derinlik", str(flow_tree.depth_of(node_id)))
    for k, v in node.detail.items():
        tbl.add_row(k.capitalize(), v)
    kids = flow_tree.children_of(node_id)
    if kids:
        tbl.add_row("Dallar", ", ".join(k.compact for k in kids))
    return _panel(tbl, "AYRINTI", focused=True)


TREE_KEYS = (
    ("+/-", "yakınlaştır"),
    ("←↑↓→", "düğüm seç"),
    ("Enter", "ayrıntı"),
    ("0", "tüm ağaç"),
    ("M", "görünüm"),
    ("Q", "çık"),
)


def history_panel() -> Panel:
    tbl = Table.grid(padding=(0, 1))
    tbl.add_column(style=DIM, width=5)
    tbl.add_column(width=1)
    tbl.add_column(style=FG, ratio=1, no_wrap=True)
    for ts, text, status in HISTORY:
        glyph, color, _ = STATUS_GLYPH[status]
        tbl.add_row(ts, Text(glyph, style=color), text)
    return _panel(tbl, "GEÇMİŞ")


def log_panel(t: float) -> Panel:
    lines = (
        ("14:02:11", "INFO ", "kayıt başladı  cihaz=dahili  16000 Hz"),
        ("14:02:13", "INFO ", "kayıt bitti  1.8 s  clipping yok"),
        ("14:02:13", "ASR  ", 'faster-whisper:small  412 ms  "Firefox\'u aç"'),
        ("14:02:13", "NLU  ", "rule_based → open_app {app: firefox}  güven 0.94"),
        ("14:02:13", "GUARD", "CommandValidator: izinli  (firefox ∈ allowlist)"),
        ("14:02:14", "ACT  ", "ActionDispatcher.open_app  kod 0  96 ms"),
    )
    shown = lines[: max(1, min(len(lines), int(t * 1.5) + 1))]
    tbl = Table.grid(padding=(0, 1))
    tbl.add_column(style=DIM)
    tbl.add_column(style=CYAN_DIM)
    tbl.add_column(style=FG)
    for ts, lvl, msg in shown:
        tbl.add_row(ts, lvl, msg)
    return _panel(tbl, "ÇIKTI")


def footer(keys: tuple[tuple[str, str], ...] = KEYS) -> Text:
    out = Text()
    for key, desc in keys:
        out.append(f" {key} ", style=f"bold {FG} on {CYAN_DIM}").append(f" {desc}   ", style=DIM)
    return out


def render_frame(
    level: float,
    t: float,
    mode: str,
    width: int,
    height: int,
    zoom: int = 1,
    selected: str | None = None,
) -> Layout:
    """Saf fonksiyon: seviye + zaman → tam ekran Layout. Mikrofon/terminal bilmez."""
    if mode == "tree":
        return render_tree_frame(level, t, width, height, zoom, selected)
    root = Layout()
    root.split_column(
        Layout(header(level > 0.05, t), name="hdr", size=1),
        Layout(name="mid", ratio=1),
        Layout(log_panel(t), name="log", size=8),
        Layout(footer(), name="ftr", size=1),
    )
    left_w, right_w = 38, 36
    root["mid"].split_row(
        Layout(commands_panel(), name="left", size=left_w),
        Layout(name="center", ratio=1),
        Layout(name="right", size=right_w),
    )
    root["mid"]["right"].split_column(
        Layout(last_action_panel("success"), name="last", size=7),
        Layout(history_panel(), name="hist"),
    )
    draw = network if mode == "net" else waveform
    viz_title = "SES AĞI" if mode == "net" else "DALGA FORMU"
    center_cols = max(10, width - left_w - right_w - 4)
    center_rows = max(4, height - 1 - 8 - 1 - 6 - 2)
    viz = _panel(
        Align.center(draw(level, center_cols, center_rows, t), vertical="middle"),
        f"{viz_title}  ·  seviye {level:4.2f}",
    )
    root["mid"]["center"].split_column(
        Layout(viz, name="viz", ratio=1),
        Layout(_panel(stage_table(level, t), "AKIŞ"), name="stages", size=6),
    )
    return root


def render_tree_frame(
    level: float, t: float, width: int, height: int, zoom: int, selected: str | None
) -> Layout:
    """Ses akış ağacı görünümü: merkezde ağaç, sağda seçili düğümün ayrıntısı."""
    reveal = int(t * 1.2)  # kayıt bitince adımlar sırayla belirir
    if selected is None:
        selected = flow_tree.MAIN_PATH[min(len(flow_tree.MAIN_PATH) - 1, max(0, reveal))]
    right_w = 40
    root = Layout()
    root.split_column(
        Layout(header(level > 0.05, t), name="hdr", size=1),
        Layout(name="mid", ratio=1),
        Layout(
            _panel(Align.center(waveform(level, max(10, width - 4), 2, t)), "SES SEVİYESİ"),
            name="wave",
            size=4,
        ),
        Layout(footer(TREE_KEYS), name="ftr", size=1),
    )
    root["mid"].split_row(Layout(name="tree", ratio=1), Layout(name="right", size=right_w))
    root["mid"]["right"].split_column(
        Layout(detail_panel(selected), name="detail", size=14),
        Layout(history_panel(), name="hist"),
    )
    tree_w = max(20, width - right_w - 4)
    tree_h = max(5, height - 1 - 4 - 1 - 2)
    tree = flow_tree.render_tree(
        zoom, selected, tree_w, tree_h, reveal_depth=reveal, pulse=0.5 + level / 2
    )
    root["mid"]["tree"].update(
        _panel(tree, f"SES AKIŞ AĞACI  ·  yakınlaştırma {zoom}  ·  seçili {selected}")
    )
    return root


# --- Çalıştırıcı ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--mode", choices=("wave", "net", "tree"), default="wave")
    ap.add_argument("--zoom", type=int, choices=(0, 1, 2), default=1)
    ap.add_argument("--select", default=None, help="tree modunda seçili düğüm kimliği")
    ap.add_argument("--seconds", type=float, default=12.0)
    ap.add_argument("--fps", type=int, default=15)
    ap.add_argument(
        "--snapshot", action="store_true", help="Tek kare bas, animasyon yok (CI/test)."
    )
    args = ap.parse_args(argv)

    console = Console()
    w, h = console.size.width, console.size.height
    if args.snapshot:
        console.print(
            render_frame(
                0.7, 9.0 if args.mode == "tree" else 1.0, args.mode, w, h, args.zoom, args.select
            )
        )
        return 0
    t0 = time.monotonic()
    try:
        with Live(
            render_frame(0.0, 0.0, args.mode, w, h),
            console=console,
            screen=True,
            refresh_per_second=args.fps,
        ) as live:
            while (t := time.monotonic() - t0) < args.seconds:
                live.update(render_frame(fake_level(t), t, args.mode, w, h, args.zoom, args.select))
                time.sleep(1 / args.fps)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
