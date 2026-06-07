"""
依序處理第 2-9 冊：OCR + OpenAI 翻譯 + 直排中文 PDF
"""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm
from mokuro.run import run

COMIC_DIR = Path("/Users/anderson/Documents/comic")
OCR_DIR   = COMIC_DIR / "_ocr"
DESKTOP   = Path("/Users/anderson/Desktop")
FONT      = "/System/Library/Fonts/STHeiti Light.ttc"

VOLUMES = sorted([
    d for d in COMIC_DIR.iterdir()
    if d.is_dir() and d.name != "_ocr"
])

# 第 1 冊已完成，從第 2 冊開始
VOLUMES = VOLUMES[1:]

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
    img_paths = sorted(vol_dir.glob("*.jpg"))
    pages = []
    for p in tqdm(img_paths, desc=f"  渲染 {vol_dir.name[:30]}..."):
        img = Image.open(p).convert("RGB")
        jp = (ocr_vol_dir / p.name).with_suffix(".json")
        if jp.exists():
            data = json.loads(jp.read_text(encoding="utf-8"))
            img = render_page(img, data.get("blocks", []))
        pages.append(img)
    pages[0].save(out_pdf, save_all=True, append_images=pages[1:])
    print(f"  PDF 儲存：{out_pdf}")

for i, vol in enumerate(VOLUMES, start=2):
    print(f"\n{'='*60}")
    print(f"第 {i} 冊：{vol.name[:50]}...")
    print(f"{'='*60}")

    # OCR + 翻譯
    print("  [1/2] OCR + 翻譯中...")
    run(str(vol), translate=True, disable_confirmation=True, legacy_html=False)

    # 產 PDF
    num = i
    out_pdf = DESKTOP / f"JUMBO MAX 第{num}冊 (直排中文).pdf"
    ocr_vol_dir = OCR_DIR / vol.name
    print(f"  [2/2] 產生 PDF...")
    make_pdf(vol, ocr_vol_dir, out_pdf)

print("\n全部完成！")
