"""experiments/ui/voxflow_tui_prototype.py için duman testi: Live/terminal açılmaz."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "experiments/ui/voxflow_tui_prototype.py"


def _snapshot(mode: str, *extra: str, columns: str = "100") -> str:
    out = subprocess.run(
        [sys.executable, str(SCRIPT), "--snapshot", "--mode", mode, *extra],
        capture_output=True,
        text=True,
        env={"COLUMNS": columns, "LINES": "30", "TERM": "dumb", "PATH": ""},
        check=True,
    )
    return out.stdout


def test_snapshot_wave_has_all_regions() -> None:
    text = _snapshot("wave")
    for needle in (
        "VOXFLOW",
        "KOMUTLAR",
        "SON İŞLEM",
        "GEÇMİŞ",
        "AKIŞ",
        "ÇIKTI",
        "DOĞRULAMA",
        "Enter",
        "Esc",
    ):
        assert needle in text


def test_snapshot_net_renders_braille() -> None:
    text = _snapshot("net")
    assert any("⠀" < ch <= "⣿" for ch in text)


def test_level_color_moves_from_pink_to_red() -> None:
    sys.path.insert(0, str(SCRIPT.parent))
    from voxflow_tui_prototype import level_color

    assert level_color(0.0) == "#ffaac4"
    assert level_color(1.0) == "#ff2040"
    mid = int(level_color(0.5)[3:5], 16)  # yeşil kanalı ortada olmalı
    assert 32 < mid < 170


def test_flow_tree_nodes_map_to_real_domain_names() -> None:
    sys.path.insert(0, str(SCRIPT.parent))
    import flow_tree

    from voice_assistant.domain.schemas import ActionStatus, Intent

    intents = {i.value for i in Intent}
    statuses = {s.value.upper() for s in ActionStatus}
    for node in flow_tree.NODES:
        if node.kind == "success" and node.parent == "tx":
            assert node.label in intents
        if "sonuç" in node.detail and node.detail["sonuç"].isupper():
            assert node.detail["sonuç"] in statuses
    assert flow_tree.MAIN_PATH[0] == "mic" and flow_tree.MAIN_PATH[-1] == "reply"


def test_flow_tree_layout_has_no_overlapping_labels() -> None:
    sys.path.insert(0, str(SCRIPT.parent))
    import flow_tree

    for zoom in (0, 1, 2):
        lay = flow_tree.layout(zoom)
        seen: set[tuple[int, int]] = set()
        for nid, (x, y) in lay.pos.items():
            cells = {(x + i, y) for i in range(lay.width[nid])}
            assert not cells & seen, f"zoom {zoom}: {nid} çakışıyor"
            seen |= cells


def test_snapshot_tree_renders_main_path() -> None:
    text = _snapshot("tree", "--select", "nlu", columns="150")
    for needle in ("SES AKIŞ AĞACI", "AYRINTI", "NİYET", "DOĞRULAMA", "yakınlaştır"):
        assert needle in text
