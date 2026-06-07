"""
在另一個終端執行：python watch_progress.py
每秒刷新，顯示各冊動態進度條。
"""
import time
from pathlib import Path
from rich.live import Live
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn, MofNCompleteColumn, TimeRemainingColumn
from rich.console import Console
from rich.layout import Layout
from rich import box

COMIC_DIR = Path("/Users/anderson/Documents/comic")
OCR_DIR   = COMIC_DIR / "_ocr"
DESKTOP   = Path("/Users/anderson/Desktop")

IMG_EXTS = {".jpg", ".jpeg", ".png", ".avif", ".webp"}

def get_volumes():
    return sorted([d for d in COMIC_DIR.iterdir() if d.is_dir() and d.name != "_ocr"])

def count_files(directory, exts=None):
    if not directory.exists():
        return 0
    if exts:
        return sum(1 for f in directory.iterdir() if f.suffix.lower() in exts)
    return sum(1 for f in directory.iterdir() if f.suffix == ".json")

def build_table(volumes):
    table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
    table.add_column("冊數", width=6, justify="center")
    table.add_column("進度條", width=34)
    table.add_column("頁數", width=10, justify="right")
    table.add_column("%", width=6, justify="right")
    table.add_column("PDF", width=4, justify="center")

    total_img = total_json = 0
    for i, vol in enumerate(volumes, start=1):
        img_count  = count_files(vol, IMG_EXTS)
        json_count = count_files(OCR_DIR / vol.name)
        pdf_done   = (DESKTOP / f"JUMBO MAX 第{i}冊 (直排中文).pdf").exists()
        total_img  += img_count
        total_json += json_count

        pct = json_count / img_count if img_count else 0
        filled = int(pct * 30)
        bar_str = "[green]" + "█" * filled + "[dim]" + "░" * (30 - filled) + "[/]"

        if json_count == img_count and img_count > 0:
            status = "[green]✅[/]"
        elif json_count > 0:
            status = "[yellow]⏳[/]"
        else:
            status = ""

        table.add_row(
            f"第 {i} 冊",
            bar_str,
            f"{json_count}/{img_count}",
            f"{pct*100:.0f}%",
            "✅" if pdf_done else "",
        )

    # 整體進度列
    if total_img:
        pct = total_json / total_img
        filled = int(pct * 30)
        bar_str = "[bold cyan]" + "█" * filled + "[dim]" + "░" * (30 - filled) + "[/]"
        table.add_row(
            "[bold]總計[/]",
            bar_str,
            f"[bold]{total_json}/{total_img}[/]",
            f"[bold]{pct*100:.0f}%[/]",
            "",
            style="bold",
        )
    return table

def main():
    console = Console()
    volumes = get_volumes()
    with Live(build_table(volumes), refresh_per_second=1, console=console) as live:
        while True:
            live.update(build_table(volumes))
            time.sleep(1)

if __name__ == "__main__":
    main()
