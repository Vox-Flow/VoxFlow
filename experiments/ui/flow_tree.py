"""VoxFlow ses akış ağacı: her düğüm gerçek bir işlem adımı ya da diyalog sonucudur.

Ana yol: MİKROFON → SES PARÇALARI → ASR → TRANSKRİPT → NİYET → DOĞRULAMA → EYLEM → YANIT.
Yan dallar `domain/schemas.py` (Intent, ActionStatus) ve `domain/errors.py` (E_* kodları)
ile birebir eşleşir; dekoratif düğüm yoktur. Veriler sahte örnek bir oturumdur.

Çizim: karakter ızgarası + stil haritası → `rich.text.Text`. Yakınlaştırma (0/1/2) etiket
ayrıntısını ve aralığı değiştirir; ızgara pencereye sığmazsa görünüm seçili düğüme ortalanır.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from rich.text import Text

# Düğüm türleri ve renkleri (tek vurgu: mercan ana yol; anlam renkleri yalnızca sonuç için)
KIND_STYLE = {
    "main": "#ff6b81",  # mercan
    "success": "#3ddc84",
    "clarify": "#f5b700",
    "reject": "#b04a5a",  # soluk kırmızı
    "cancel": "#5b6b6a",
}
DIM = "#5b6b6a"
FG = "#e6f1f0"
GLYPH = {"main": "●", "success": "●", "clarify": "◐", "reject": "○", "cancel": "○"}


@dataclass(frozen=True)
class FlowNode:
    id: str
    label: str
    kind: str
    parent: str | None
    detail: dict[str, str] = field(default_factory=dict)
    short: str | None = None  # yakınlaştırma 0 için kısa etiket

    @property
    def compact(self) -> str:
        return self.short or self.label


def _n(
    id_: str, label: str, kind: str, parent: str | None, short: str | None = None, **detail: str
) -> FlowNode:
    return FlowNode(id_, label, kind, parent, detail, short)


# Örnek oturum: "Firefox'u aç" başarıyla işlendi; diğer dallar olası sonuçlar.
NODES: tuple[FlowNode, ...] = (
    _n(
        "mic",
        "MİKROFON",
        "main",
        None,
        durum="kayıt",
        cihaz="dahili (PipeWire)",
        örnekleme="16 kHz mono",
    ),
    _n(
        "chunks",
        "SES PARÇALARI",
        "main",
        "mic",
        "SES",
        durum="tamam",
        süre="1.8 s",
        kalite="clipping yok",
    ),
    _n("e_audio", "kayıt yok → E_AUDIO", "reject", "mic", "E_AUDIO", durum="olası", kod="E_AUDIO"),
    _n(
        "asr",
        "ASR faster-whisper:small",
        "main",
        "chunks",
        "ASR",
        durum="tamam",
        süre="412 ms",
        cihaz="CPU",
    ),
    _n(
        "e_asr",
        "ASR yok → E_ASR_UNAVAILABLE",
        "reject",
        "chunks",
        "E_ASR",
        durum="olası",
        kod="E_ASR_UNAVAILABLE",
    ),
    _n(
        "tx",
        "TRANSKRİPT",
        "main",
        "asr",
        "METİN",
        durum="tamam",
        metin='"Firefox\'u aç"',
        güven="0.94",
    ),
    _n(
        "nlu",
        "NİYET rule_based",
        "main",
        "tx",
        "NİYET",
        durum="tamam",
        niyet="open_app",
        slot="{app: firefox}",
        süre="3 ms",
    ),
    _n("i_task", "create_task", "success", "tx", durum="olası", örnek='"yarına toplantı ekle"'),
    _n("i_note", "create_note", "success", "tx", durum="olası", örnek='"not al: süt al"'),
    _n("i_list", "list_tasks", "success", "tx", durum="olası", örnek='"görevlerimi listele"'),
    _n(
        "i_clar",
        "eksik bilgi → soru bekleniyor",
        "clarify",
        "tx",
        "SORU",
        durum="olası",
        sonuç="NEEDS_CLARIFICATION",
    ),
    _n(
        "i_unsup",
        "desteklenmiyor → güvenli ret",
        "reject",
        "tx",
        "RET",
        durum="olası",
        sonuç="UNSUPPORTED",
    ),
    _n("i_unk", "anlaşılmadı → UNKNOWN", "reject", "tx", "UNKNOWN", durum="olası", sonuç="UNKNOWN"),
    _n("i_cancel", "kullanıcı iptali", "cancel", "tx", "İPTAL", durum="olası", sonuç="CANCELLED"),
    _n(
        "val",
        "DOĞRULAMA CommandValidator",
        "main",
        "nlu",
        "DOĞRULAMA",
        durum="tamam",
        sonuç="allowlist ✓ firefox",
        süre="3 ms",
    ),
    _n(
        "v_deny",
        "izinsiz → E_NOT_ALLOWED",
        "reject",
        "nlu",
        "E_NOT_ALLOWED",
        durum="olası",
        kod="E_NOT_ALLOWED",
    ),
    _n(
        "v_conf",
        "onay bekleniyor",
        "clarify",
        "nlu",
        "ONAY",
        durum="olası",
        sonuç="NEEDS_CONFIRMATION",
    ),
    _n(
        "t_date",
        "tarih çözümle dates.py",
        "success",
        "i_task",
        "TARİH",
        durum="olası",
        örnek="yarın → 2026-12-06",
    ),
    _n("t_save", "görev kaydedildi store", "success", "t_date", "KAYIT", durum="olası"),
    _n("n_save", "not kaydedildi store", "success", "i_note", "KAYIT", durum="olası"),
    _n("l_out", "bugün 2 görev", "success", "i_list", "LİSTE", durum="olası"),
    _n(
        "act",
        "EYLEM ActionDispatcher.open_app",
        "main",
        "val",
        "EYLEM",
        durum="tamam",
        komut="firefox",
        kod="0",
        süre="96 ms",
    ),
    _n(
        "a_nf",
        "uygulama yok → E_APP_NOT_FOUND",
        "reject",
        "val",
        "E_APP_NOT_FOUND",
        durum="olası",
        kod="E_APP_NOT_FOUND",
    ),
    _n(
        "reply",
        "YANIT pyttsx3",
        "main",
        "act",
        "YANIT",
        durum="tamam",
        metin="İzinli uygulama açıldı.",
        tts="pyttsx3",
    ),
    _n(
        "a_err",
        "eylem hatası → E_ACTION",
        "reject",
        "act",
        "E_ACTION",
        durum="olası",
        kod="E_ACTION",
    ),
)
BY_ID = {n.id: n for n in NODES}
MAIN_PATH = tuple(n.id for n in NODES if n.kind == "main")


def depth_of(node_id: str) -> int:
    d, cur = 0, BY_ID[node_id]
    while cur.parent is not None:
        cur = BY_ID[cur.parent]
        d += 1
    return d


def children_of(node_id: str) -> list[FlowNode]:
    return [n for n in NODES if n.parent == node_id]


# --- Izgara ---------------------------------------------------------------------------------


class Grid:
    def __init__(self, w: int, h: int) -> None:
        self.w, self.h = w, h
        self.ch = [[" "] * w for _ in range(h)]
        self.st = [[""] * w for _ in range(h)]

    def put(self, x: int, y: int, s: str, style: str) -> None:
        for i, c in enumerate(s):
            if 0 <= x + i < self.w and 0 <= y < self.h:
                self.ch[y][x + i] = c
                self.st[y][x + i] = style

    def get(self, x: int, y: int) -> str:
        return self.ch[y][x] if 0 <= x < self.w and 0 <= y < self.h else " "

    def window(self, x0: int, y0: int, w: int, h: int) -> Text:
        out = Text()
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                if 0 <= x < self.w and 0 <= y < self.h:
                    out.append(self.ch[y][x], style=self.st[y][x])
                else:
                    out.append(" ")
            if y < y0 + h - 1:
                out.append("\n")
        return out


@dataclass
class TreeLayout:
    pos: dict[str, tuple[int, int]]  # düğüm → (x, y) etiket başlangıcı
    width: dict[str, int]  # düğüm → etiket genişliği
    grid_w: int
    grid_h: int


def _label(node: FlowNode, zoom: int) -> str:
    if zoom == 0:
        return node.compact[:14]
    return f"{GLYPH[node.kind]} {node.label}"


def _ordered_children(node_id: str) -> list[FlowNode]:
    """Ana yol çocuğu ortada, diğer dallar üst/alt yarıya paylaştırılır."""
    kids = children_of(node_id)
    main = [k for k in kids if k.kind == "main"]
    others = [k for k in kids if k.kind != "main"]
    half = (len(others) + 1) // 2
    return others[:half] + main + others[half:]


def layout(zoom: int) -> TreeLayout:
    """Düzenli ağaç: her alt ağaç kendi yaprak sayısı kadar satır alır, çizgiler kesişmez."""
    gap = (4, 6, 8)[zoom]
    row_step = (1, 2, 3)[zoom]
    rows: dict[str, int] = {}
    next_leaf = [0]

    def place(node_id: str) -> int:
        kids = _ordered_children(node_id)
        if not kids:
            rows[node_id] = next_leaf[0] * row_step
            next_leaf[0] += 1
        else:
            ys = [place(k.id) for k in kids]
            main = [k for k in kids if k.kind == "main"]
            # ana yol düz kalsın: ebeveyn, ana çocuğun satırına hizalanır
            rows[node_id] = rows[main[0].id] if main else (ys[0] + ys[-1]) // 2
        return rows[node_id]

    roots = [n for n in NODES if n.parent is None]
    for r in roots:
        place(r.id)
    widths = {n.id: len(_label(n, zoom)) for n in NODES}
    cols: dict[int, list[FlowNode]] = {}
    for n in NODES:
        cols.setdefault(depth_of(n.id), []).append(n)
    col_x: dict[int, int] = {}
    x = 1
    for d in sorted(cols):
        col_x[d] = x
        x += max(widths[n.id] for n in cols[d]) + gap
    pos = {n.id: (col_x[depth_of(n.id)], rows[n.id] + 1) for n in NODES}
    grid_h = max(rows.values()) + 3
    return TreeLayout(pos, widths, x, grid_h)


def render_tree(
    zoom: int,
    selected: str,
    view_w: int,
    view_h: int,
    reveal_depth: int = 99,
    pulse: float = 1.0,
) -> Text:
    """Ağacı çizer ve seçili düğüme ortalanmış pencereyi döndürür.

    `pulse` (0..1) ana yolun parlaklığı: kayıt sırasında ses seviyesiyle nefes alır.
    """
    lay = layout(zoom)
    g = Grid(lay.grid_w, lay.grid_h)
    visible = {n.id for n in NODES if depth_of(n.id) <= reveal_depth}
    main_style = KIND_STYLE["main"] if pulse > 0.5 else "#b04a5a"
    # kenarlar
    for parent in NODES:
        if parent.id not in visible:
            continue
        kids = [k for k in children_of(parent.id) if k.id in visible]
        if not kids:
            continue
        px, py = lay.pos[parent.id]
        px_end = px + lay.width[parent.id]
        mid = px_end + (lay.pos[kids[0].id][0] - px_end) // 2
        rows_k = sorted(lay.pos[k.id][1] for k in kids)
        straight = py in rows_k
        up, down = rows_k[0] < py, rows_k[-1] > py
        g.put(px_end, py, "─" * (mid - px_end), DIM)
        junction = {
            (True, True, True): "┼",
            (True, False, True): "┬",
            (True, True, False): "┴",
            (False, True, True): "┤",
            (False, True, False): "╯",
            (False, False, True): "╮",
            (True, False, False): "─",
        }[(straight, up, down)]
        g.put(mid, py, junction, DIM)
        for y in range(rows_k[0] + 1, rows_k[-1]):
            if y != py:
                g.put(mid, y, "│", DIM)
        for k in kids:
            kx, ky = lay.pos[k.id]
            kind_style = main_style if k.kind == "main" else KIND_STYLE[k.kind]
            if ky != py:
                corner = "╭" if ky == rows_k[0] else ("╰" if ky == rows_k[-1] else "├")
                g.put(mid, ky, corner, DIM)
            g.put(mid + 1, ky, "─" * (kx - mid - 1), kind_style if k.kind == "main" else DIM)
    # düğümler
    for n in NODES:
        if n.id not in visible:
            continue
        x, y = lay.pos[n.id]
        style = main_style if n.kind == "main" else KIND_STYLE[n.kind]
        if n.kind == "main":
            style = f"bold {style}"
        if n.id == selected:
            style = f"bold {FG} on {KIND_STYLE[n.kind]}"
        g.put(x, y, _label(n, zoom), style)
        if zoom == 2 and n.detail:
            first = next(iter(n.detail.items()))
            g.put(x + 2, y + 1, f"{first[0]}: {first[1]}"[: lay.width[n.id] + 6], DIM)
    sx, sy = lay.pos[selected]
    x0 = max(0, min(lay.grid_w - view_w, sx + lay.width[selected] // 2 - view_w // 2))
    y0 = max(0, min(lay.grid_h - view_h, sy - view_h // 2))
    if lay.grid_w <= view_w:
        x0 = 0
    if lay.grid_h <= view_h:
        y0 = 0
    return g.window(x0, y0, view_w, view_h)
