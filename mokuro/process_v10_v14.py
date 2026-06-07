"""
處理第 10-14 冊：OCR + OpenAI 翻譯 + 直排中文 PDF
"""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm
from mokuro.run import run

COMIC_DIR = Path("/Users/anderson/Desktop/JUMBO MAX v01-09")
OCR_DIR   = COMIC_DIR / "_ocr"
DESKTOP   = Path("/Users/anderson/Desktop")
FONT      = "/System/Library/Fonts/STHeiti Light.ttc"

VOLUMES = [
    COMIC_DIR / "JUMBO MAX v10",
    COMIC_DIR / "JUMBO MAX v11",
    COMIC_DIR / "JUMBO MAX v12",
    COMIC_DIR / "JUMBO MAX v13",
    COMIC_DIR / "JUMBO_MAX_v14",
]

def draw_vertical(draw, text, font, x0, y0, x1, y1, fs, color):
    pad, col_w, row_h = 3, fs + 2, fs + 2
    col_x = x1 - pad - fs
    cy = y0 + pad
    for ch in text:
        if cy + fs > y1 - pad:
            col_x -= col_w
            cy = y0 + pad
            if col_x < x0 + pad:
                break
        draw.text((col_x, cy), ch, font=font, fill=color)
        cy += row_h

def render_page(img, blocks):
    img = img.copy()
    draw = ImageDraw.Draw(img)
    for blk in blocks:
        lines_zh = [l for l in (blk.get("lines_zh") or []) if l]
        if not lines_zh:
            continue
        text = "".join(lines_zh).strip()
        if not text:
            continue
        x0, y0, x1, y1 = [int(v) for v in blk["box"]]
        bh, bw = max(y1 - y0, 20), max(x1 - x0, 20)
        fs = max(11, min(int(bh * 0.38), int(bw * 0.38), 26))
        try:
            font = ImageFont.truetype(FONT, fs)
        except Exception:
            font = ImageFont.load_default()
        draw.rectangle([x0, y0, x1, y1], fill=(255, 255, 255))
        draw.rectangle([x0, y0, x1, y1], outline=(180, 180, 220), width=1)
        draw_vertical(draw, text, font, x0, y0, x1, y1, fs, (10, 60, 160))
    return img

def make_pdf(vol_dir, ocr_vol_dir, out_pdf):
    img_paths = sorted(vol_dir.glob("*.jpg")) or sorted(vol_dir.glob("*.avif")) or sorted(p for p in vol_dir.iterdir() if p.suffix.lower() in {'.jpg','.jpeg','.png','.avif','.webp'})
    pages = []
    for p in tqdm(img_paths, desc=f"  渲染 {vol_dir.name[:30]}..."):
        img = Image.open(p).convert("RGB")
        jp = (ocr_vol_dir / p.name).with_suffix(".json")
        if jp.exists():
            data = json.loads(jp.read_text(encoding="utf-8"))
            img = render_page(img, data.get("blocks", []))
        pages.append(img)
    if pages:
        pages[0].save(out_pdf, save_all=True, append_images=pages[1:])
        print(f"  PDF 儲存：{out_pdf}")

for i, vol in enumerate(VOLUMES, start=10):
    print(f"\n{'='*60}")
    print(f"第 {i} 冊：{vol.name}")
    print(f"{'='*60}")

    print("  [1/2] OCR + 翻譯中...")
    run(str(vol), translate=True, disable_confirmation=True, legacy_html=False)

    out_pdf = DESKTOP / f"JUMBO MAX 第{i}冊 (直排中文).pdf"
    ocr_vol_dir = OCR_DIR / vol.name
    print(f"  [2/2] 產生 PDF...")
    make_pdf(vol, ocr_vol_dir, out_pdf)

print("\n全部完成！")
