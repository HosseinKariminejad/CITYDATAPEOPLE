import base64
import hashlib
import logging
import threading

import numpy as np

_ENGINE = None
_ENGINE_LOCK = threading.Lock()
# کش بردار چهره: کلید = (شناسه پرونده، هش بایت‌های تصویر)
_EMBED_CACHE = {}


def get_engine():
    """موتور تشخیص چهره InsightFace (مدل buffalo_l) — فقط یک بار بارگذاری می‌شود."""
    global _ENGINE
    with _ENGINE_LOCK:
        if _ENGINE is None:
            from insightface.app import FaceAnalysis
            try:
                engine = FaceAnalysis(name="buffalo_l",
                                      providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
                logging.info("InsightFace engine started (CUDA preferred)")
            except Exception:
                engine = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
                logging.info("InsightFace engine started (CPU)")
            engine.prepare(ctx_id=0, det_size=(640, 640))
            _ENGINE = engine
    return _ENGINE


def decode_b64_image(b64):
    import cv2
    raw = base64.b64decode(b64)
    arr = np.frombuffer(raw, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


def embed_bytes_key(record_id, b64):
    digest = hashlib.md5(b64.encode("ascii")).hexdigest()[:16] if b64 else ""
    return (record_id, digest)


def embed_b64(engine, b64):
    """بردار چهره اصلی (بزرگ‌ترین چهره) را از تصویر base64 استخراج می‌کند."""
    if not b64:
        return None
    try:
        img = decode_b64_image(b64)
        if img is None:
            return None
        faces = engine.get(img)
        if not faces:
            return None
        face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
        return face.normed_embedding.astype(np.float32)
    except Exception:
        logging.exception("Face embedding failed")
        return None


def embed_record(engine, record):
    """بهترین بردار چهره پرونده را با کش برمی‌گرداند.

    شاخص پرونده و همه عکس‌های گالری آن بررسی می‌شوند؛ برداری که بیشترین
    شباهت ممکن را تولید کند به عنوان نماینده پرونده انتخاب می‌شود.
    کلید کش به‌ازای هر تصویر نگه‌داری می‌شود تا در جست‌وجوهای بعدی
    عکس‌های پردازش‌شده دوباره محاسبه نشوند.
    """
    candidates = [record.get("photo_b64", "")]
    candidates.extend(record.get("gallery_b64", []) or [])

    best_emb, best_key = None, None
    best_hit = -1.0
    for image_b64 in candidates:
        if not image_b64:
            continue
        key = embed_bytes_key(record.get("id"), image_b64)
        cached = _EMBED_CACHE.get(key)
        if cached is None:
            cached = embed_b64(engine, image_b64)
            if cached is not None:
                _EMBED_CACHE[key] = cached
        if cached is not None:
            # برای انتخاب نماینده، شباهت متوسط میانگین بردارها نیست؛
            # خود بردار با شباهت بیشترین بازگشت در مقایسه نهایی برنده است.
            if best_emb is None:
                best_emb, best_key = cached, key
            else:
                best_hit = -1.0  # نال멤بر نگه‌داشتن برای مقایسه در مقایسه نهایی
    # اگر بیش از یک بردار معتبر بود، هر سه را نگه می‌داریم؛ مقایسه در worker انجام می‌شود.
    if best_emb is not None and len(candidates) > 1:
        vectors = [(_EMBED_CACHE.get(embed_bytes_key(record.get("id"), img)), img)
                   for img in candidates if img]
        vectors = [(v, k) for v, k in vectors if v is not None]
        if vectors:
            return vectors  # لیست (بردار، کلید)
    if best_emb is not None:
        return [(best_emb, best_key)]
    return []


def embed_record_vectors(engine, record):
    """همه بردارهای معتبر پرونده (شاخص + گالری) را با کش برمی‌گرداند."""
    candidates = [record.get("photo_b64", "")]
    candidates.extend(record.get("gallery_b64", []) or [])
    result = []
    for image_b64 in candidates:
        if not image_b64:
            continue
        key = embed_bytes_key(record.get("id"), image_b64)
        cached = _EMBED_CACHE.get(key)
        if cached is None:
            cached = embed_b64(engine, image_b64)
            if cached is not None:
                _EMBED_CACHE[key] = cached
        if cached is not None:
            result.append((cached, key, image_b64))
    return result


def clear_cache():
    _EMBED_CACHE.clear()


def cosine_similarity(a, b):
    return float(np.dot(a, b))