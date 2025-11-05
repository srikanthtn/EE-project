"""Web utilities for HTTP requests and URL handling"""

import logging
from urllib.parse import urljoin, urlparse, unquote, parse_qs
import requests
import tldextract
from fake_useragent import UserAgent
from config import DEFAULT_UA, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)
ua = UserAgent()

def get_headers():
    try:
        return {
            "User-Agent": ua.random or DEFAULT_UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Connection": "keep-alive",
        }
    except Exception:
        return {"User-Agent": DEFAULT_UA}

def normalize_url(url):
    if not url:
        return None
    try:
        # Clean up the URL
        url = url.strip()
        url = unquote(url)  # URL decode
        
        # Handle redirects and tracking parameters
        if "?" in url:
            base, params = url.split("?", 1)
            parsed_params = parse_qs(params)
            # Look for redirect parameters
            redirect_params = ['url', 'u', 'link', 'goto', 'redirect']
            for param in redirect_params:
                if param in parsed_params and parsed_params[param]:
                    potential_url = parsed_params[param][0]
                    if potential_url.startswith(('http://', 'https://')):
                        url = potential_url
                        break
        
        # Ensure proper scheme
        parsed = urlparse(url)
        if not parsed.scheme:
            url = "https://" + url.lstrip("//")
            
        # Remove common tracking parameters
        if "?" in url:
            base, params = url.split("?", 1)
            parsed_params = parse_qs(params)
            # Remove tracking parameters
            tracking_params = ['utm_', 'ref_', 'source', 'medium', 'campaign', 'content', 'term']
            filtered_params = {k: v for k, v in parsed_params.items() 
                            if not any(t in k.lower() for t in tracking_params)}
            if filtered_params:
                param_str = "&".join(f"{k}={v[0]}" for k, v in filtered_params.items())
                url = f"{base}?{param_str}"
            else:
                url = base
                
        return url
    except Exception as e:
        logger.error(f"URL normalization error: {str(e)}")
        return None

def domain_of(url):
    try:
        parsed = urlparse(url)
        return parsed.netloc.lower()
    except Exception:
        return None

def extract_domain_name(url):
    try:
        ext = tldextract.extract(url)
        if ext.domain and ext.suffix:
            return f"{ext.domain}.{ext.suffix}"
    except Exception:
        return domain_of(url)

def http_get_text(url, timeout=REQUEST_TIMEOUT):
    try:
        resp = requests.get(url, headers=get_headers(), timeout=timeout, allow_redirects=True)
        resp.raise_for_status()
        return resp.text
    except Exception:
        return None