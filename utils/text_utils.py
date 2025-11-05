"""Text processing utilities"""

import re

PHONE_REGEX = re.compile(r'\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}\b')
EMAIL_REGEX = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
ADDRESS_LIKELY_REGEX = re.compile(r'\d{1,5}\s+[A-Za-z0-9\.\-]+\s+(Street|St|Road|Rd|Avenue|Ave|Boulevard|Blvd|Lane|Ln|Drive|Dr|Way|Court|Ct)\b', re.I)

def fuzzy_address_match(provided, found_candidates):
    if not provided or not found_candidates:
        return {"matched": False, "score": 0.0, "matched_address": None}
    p = re.sub(r'[^A-Za-z0-9 ]', ' ', provided).lower().split()
    best = (None, 0.0)
    for cand in found_candidates:
        c = re.sub(r'[^A-Za-z0-9 ]', ' ', cand).lower().split()
        intersect = set(p) & set(c)
        score = len(intersect) / max(1, len(set(p)))
        if score > best[1]:
            best = (cand, score)
    return {"matched": best[0] is not None and best[1] >= 0.5, "score": round(best[1], 2), "matched_address": best[0]}

def infer_building_type_from_text(text):
    text = (text or "").lower()
    if "suite" in text or "office" in text or "medical" in text:
        return "Commercial (low-rise office/retail) building"
    if "apartment" in text or "residence" in text or "home" in text:
        return "Residential building"
    return "Unclear / Unknown"