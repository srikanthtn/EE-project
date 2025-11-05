"""Web scraping services"""

from bs4 import BeautifulSoup
import time
import re
from utils.web_utils import http_get_text, normalize_url
from utils.text_utils import PHONE_REGEX, EMAIL_REGEX, ADDRESS_LIKELY_REGEX
from config import PHARMACY_LINK_LIMIT, PBM_LINK_LIMIT

def extract_visible_text_from_html(html):
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "svg"]):
        tag.decompose()
    text = " ".join(soup.stripped_strings)
    return re.sub(r'\s+', ' ', text)

def scrape_page_for_fields(url):
    html = http_get_text(url)
    if not html:
        return {}
        
    text = extract_visible_text_from_html(html)
    phones = PHONE_REGEX.findall(text) or []
    emails = EMAIL_REGEX.findall(text) or []
    addr_matches = [m.group(0) for m in re.finditer(ADDRESS_LIKELY_REGEX, text)]
    
    soup = BeautifulSoup(html, "html.parser")
    title = ""
    try:
        if soup.title and soup.title.string:
            title = soup.title.string.strip()
    except Exception:
        pass

    meta_desc = ""
    try:
        md = soup.find("meta", {"name": "description"}) or soup.find("meta", {"property": "og:description"})
        if md and md.get("content"):
            meta_desc = md.get("content").strip()
    except Exception:
        pass

    return {
        "url": url,
        "text": text,
        "phones": phones,
        "emails": emails,
        "addresses": addr_matches,
        "title": title,
        "meta_description": meta_desc,
    }