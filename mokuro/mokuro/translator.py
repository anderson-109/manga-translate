import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from loguru import logger

_client = None

def _get_client():
    global _client
    if _client is None:
        from openai import OpenAI
        _client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"), timeout=10.0)
    return _client

def translate_ja_to_zh(text: str) -> str | None:
    if not text.strip():
        return None
    try:
        client = _get_client()
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是漫畫翻譯專家，將日文漫畫對話翻譯成繁體中文。"
                        "只輸出翻譯結果，不要加任何解釋或標點之外的內容。"
                        "保留語氣與角色個性。"
                    ),
                },
                {"role": "user", "content": text},
            ],
            max_tokens=256,
            temperature=0.3,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.warning(f"Translation skipped: {e}")
        return None

def translate_batch(texts: list, max_workers: int = 8) -> list:
    """平行翻譯多段文字，回傳順序與輸入相同。"""
    if not texts:
        return []
    results = [None] * len(texts)
    with ThreadPoolExecutor(max_workers=min(max_workers, len(texts))) as executor:
        futures = {executor.submit(translate_ja_to_zh, t): i for i, t in enumerate(texts)}
        for future in as_completed(futures):
            results[futures[future]] = future.result()
    return results
