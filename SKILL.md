---
name: manga-translate
description: 將漫畫目錄進行 OCR + 日翻中 + 產生直排中文 PDF。當使用者說 "/manga-translate ..." 或要求翻譯漫畫、產生漫畫 PDF 時使用。
---

# manga-translate

將指定目錄的漫畫進行 OCR（文字辨識）+ 日文翻譯成繁體中文 + 產生直排中文 PDF。

## 用法

```
/manga-translate <漫畫目錄路徑> <冊號> [輸出PDF路徑]
```

**範例：**
- `/manga-translate "/Users/anderson/Desktop/JUMBO MAX v01-09/JUMBO MAX v10" 10`
- `/manga-translate /path/to/manga 5 /Users/anderson/Desktop/output.pdf`

## 執行步驟

### 1. 解析參數

從使用者輸入解析：
- `VOL_DIR`：漫畫目錄路徑（必填）
- `NUM`：冊號數字（必填，用於 PDF 命名）
- `OUT_PDF`：輸出路徑（選填，預設為 `~/Desktop/JUMBO MAX 第{NUM}冊 (直排中文).pdf`）

### 2. 環境確認

```bash
export OPENAI_API_KEY="$(grep OPENAI_API_KEY /Users/anderson/.zshrc | head -1 | sed 's/.*export OPENAI_API_KEY="//' | sed 's/"//')"
export PYTHONPATH=/Users/anderson/Documents/mokuro
```

確認 mokuro 路徑存在：`/Users/anderson/Documents/mokuro`

### 3. OCR + 翻譯（背景執行）

用 Bash `run_in_background` 執行：

```bash
cd /Users/anderson/Documents/mokuro && \
OPENAI_API_KEY="..." PYTHONPATH=/Users/anderson/Documents/mokuro \
python -c "
from mokuro.run import run
run('<VOL_DIR>', translate=True, disable_confirmation=True, legacy_html=False)
" > /tmp/manga_translate.log 2>&1
```

### 4. 進度監控

啟動 Monitor（persistent=true）每 30 秒顯示進度：

```bash
while true; do
  img=$(ls "<VOL_DIR>/" | grep -iE '\.(jpg|jpeg|png|avif|webp)$' | wc -l | tr -d ' ')
  # OCR 快取目錄在漫畫目錄的父目錄下的 _ocr/<vol_name>/
  ocr_dir="<VOL_DIR 的父目錄>/_ocr/<VOL_DIR 的名稱>"
  json=$(ls "$ocr_dir/" 2>/dev/null | grep '\.json$' | wc -l | tr -d ' ')
  json=${json:-0}
  if [ $img -gt 0 ]; then
    pct=$((json * 100 / img))
    filled=$((pct * 40 / 100))
    bar=$(python3 -c "print('#'*$filled + '.'*$((40-filled)))")
    echo "[${bar}] ${json}/${img} (${pct}%)"
  fi
  sleep 30
done
```

### 5. 等待 OCR 完成後產生 PDF

OCR 背景任務完成後，執行以下 Python 產生 PDF：

```python
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm

VOL_DIR = Path("<VOL_DIR>")
# OCR 快取位於漫畫目錄的父目錄下的 _ocr/<vol_name>/
OCR_DIR = VOL_DIR.parent / "_ocr" / VOL_DIR.name
OUT_PDF = Path("<OUT_PDF>")
FONT = "/System/Library/Fonts/STHeiti Light.ttc"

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

img_paths = sorted(p for p in VOL_DIR.iterdir() if p.suffix.lower() in {'.jpg','.jpeg','.png','.avif','.webp'})
pages = []
for p in tqdm(img_paths, desc="渲染中..."):
    img = Image.open(p).convert("RGB")
    jp = (OCR_DIR / p.name).with_suffix(".json")
    if jp.exists():
        data = json.loads(jp.read_text(encoding="utf-8"))
        img = render_page(img, data.get("blocks", []))
    pages.append(img)
if pages:
    pages[0].save(str(OUT_PDF), save_all=True, append_images=pages[1:])
    print(f"PDF 儲存：{OUT_PDF}")
```

執行方式：將上述程式碼存為暫存 Python 檔後用 Bash 執行，或直接用 `python3 -c "..."` 執行。

### 6. 完成

- 顯示 PDF 路徑與檔案大小
- 執行 `open "<OUT_PDF>"` 開啟 PDF

## 注意事項

- `OPENAI_API_KEY` 已寫入 `~/.zshrc`
- mokuro 安裝路徑：`/Users/anderson/Documents/mokuro`
- OCR 快取自動建立於 `<漫畫目錄父目錄>/_ocr/<目錄名>/`
- 已處理頁面自動跳過（增量處理）
- 翻譯 API timeout 10 秒，逾時自動跳過
- 平行翻譯：每頁所有文字框同時送 API（最多 8 個並行）
