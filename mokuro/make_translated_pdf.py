"""
Generate a PDF from manga images with Chinese translation overlaid on each text block.
Usage: python3 make_translated_pdf.py
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm

IMG_DIR = Path("/Users/anderson/Documents/comic/JUMBO MAX v01")
OCR_DIR = Path("/Users/anderson/Documents/comic/_ocr/JUMBO MAX v01")
OUT_PDF  = Path("/Users/anderson/Desktop/JUMBO MAX v01 (翻譯版).pdf")
FONT_PATH = "/System/Library/Fonts/STHeiti Light.ttc"

def wrap_text(text, font, max_width, draw):
    words = list(text)
    lines, cur = [], ""
    for ch in words:
        test = cur + ch
        w = draw.textlength(test, font=font)
        if w > max_width and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines

def render_translation(img: Image.Image, blocks: list) -> Image.Image:
    img = img.copy()
    draw = ImageDraw.Draw(img)
    W, H = img.size

    for blk in blocks:
        lines_zh = [l for l in (blk.get("lines_zh") or []) if l]
        if not lines_zh:
            continue
        text = " ".join(lines_zh).strip()
        if not text:
            continue

        x0, y0, x1, y1 = [int(v) for v in blk["box"]]
        box_w = max(x1 - x0, 60)
        box_h = max(y1 - y0, 20)

        font_size = max(12, min(int(box_h * 0.35), 22))
        try:
            font = ImageFont.truetype(FONT_PATH, font_size)
        except Exception:
            font = ImageFont.load_default()

        wrapped = wrap_text(text, font, box_w - 6, draw)
        line_h = font_size + 4
        total_h = len(wrapped) * line_h + 4

        # cover the original text box
        draw.rectangle([x0, y0, x1, y1], fill=(255, 255, 255))
        draw.rectangle([x0, y0, x1, y1], outline=(100, 140, 200), width=1)

        for i, line in enumerate(wrapped):
            draw.text((x0 + 3, y0 + 2 + i * line_h), line, font=font, fill=(10, 60, 160))

    return img

def main():
    img_paths = sorted(IMG_DIR.glob("*.jpg"))
    print(f"Found {len(img_paths)} pages")

    pages = []
    for img_path in tqdm(img_paths, desc="Rendering pages"):
        img = Image.open(img_path).convert("RGB")
        json_path = (OCR_DIR / img_path.name).with_suffix(".json")
        if json_path.exists():
            data = json.loads(json_path.read_text(encoding="utf-8"))
            img = render_translation(img, data.get("blocks", []))
        pages.append(img)

    print(f"Saving PDF to {OUT_PDF} ...")
    pages[0].save(OUT_PDF, save_all=True, append_images=pages[1:])
    print("Done!")

if __name__ == "__main__":
    main()
