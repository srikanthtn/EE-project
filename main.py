"""Main entry point for pharmacy fraud detection"""

import json
import logging
import os
import tempfile
from datetime import datetime
from services.geocoding import geocode_address_gcp, check_street_view
from services.scraping import scrape_page_for_fields
from utils.web_utils import normalize_url, extract_domain_name, http_get_text
from utils.text_utils import fuzzy_address_match, infer_building_type_from_text
from config import PHARMACY_LINK_LIMIT, PBM_LINK_LIMIT, SEARCH_RESULTS_TO_FETCH

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def select_links_for_scraping(main_url, pbm_name=None):
    """Select links to scrape from pharmacy website and PBM search"""
    from bs4 import BeautifulSoup
    import requests
    from urllib.parse import urljoin, urlparse
    
    pharmacy_links = []
    pbm_links = []
    pbm_main_url = None
    
    # Get pharmacy links
    html = http_get_text(main_url)
    if html:
        soup = BeautifulSoup(html, "html.parser")
        base_netloc = urlparse(main_url).netloc.split(':')[0]
        
        for a in soup.find_all('a', href=True):
            href = a['href'].strip()
            if href.startswith(('mailto:', 'tel:')):
                continue
                
            joined = urljoin(main_url, href)
            parsed = urlparse(joined)
            if parsed.netloc and parsed.netloc.endswith(base_netloc):
                normalized = normalize_url(f"{parsed.scheme}://{parsed.netloc}{parsed.path}")
                if normalized not in pharmacy_links:
                    pharmacy_links.append(normalized)
                    
            if len(pharmacy_links) >= PHARMACY_LINK_LIMIT:
                break
                
    # Ensure main URL is first
    if main_url not in pharmacy_links:
        pharmacy_links.insert(0, main_url)
    
    # Get PBM links if name provided
    if pbm_name:
        try:
            search_url = f"https://html.duckduckgo.com/html?q={pbm_name}+PBM+official+website"
            resp = requests.get(search_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
            if resp.ok:
                soup = BeautifulSoup(resp.text, "html.parser")
                results = soup.select("a.result__a") or soup.find_all("a", href=True)
                
                for a in results:
                    href = a.get('href')
                    if href and href.startswith(('http://', 'https://')):
                        if not pbm_main_url:
                            pbm_main_url = normalize_url(href)
                        if href not in pbm_links:
                            pbm_links.append(normalize_url(href))
                        if len(pbm_links) >= PBM_LINK_LIMIT:
                            break
                            
        except Exception as e:
            logger.error(f"Error getting PBM links: {e}")
            
    return pharmacy_links[:PHARMACY_LINK_LIMIT], pbm_links[:PBM_LINK_LIMIT], pbm_main_url

def analyze_pharmacy(pharmacy_name, pbm_name=None, provided_address=None):
    """Main analysis function"""
    result = {
        "pharmacy_summary": {
            "name": pharmacy_name,
            "score": 0,
            "anomaly_level": "Unknown",
            "type": "Pharmacy",
            "num_of_products": None,
            "reversal_rate_percent": 0,
            "refills_scripts": False,
            "aberrant_quantities": False,
            "num_of_plans": None
        },
        "google_map_url": None,
        "validation_checks": {},
        "website_analysis_raw": {},
        "detailed_summary": ""
    }
    
    # Find pharmacy website
    logger.info(f"Searching for {pharmacy_name}")
    pharmacy_search = f"{pharmacy_name} pharmacy official website"
    
    try:
        import requests
        from bs4 import BeautifulSoup
        from utils.web_utils import get_headers

        headers = get_headers()
        headers["Accept"] = "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
        headers["Accept-Language"] = "en-US,en;q=0.5"
        headers["Referer"] = "https://duckduckgo.com/"

        main_url = None

        # Try a sequence of search endpoints to improve reliability in restricted networks
        # Only use DuckDuckGo for searches (no Bing fallback per user request).
        search_endpoints = [
            ("https://duckduckgo.com/html", "DuckDuckGo (primary)"),
            ("https://html.duckduckgo.com/html", "DuckDuckGo (alt)")
        ]

        def extract_first_link(html_text):
            soup = BeautifulSoup(html_text, "html.parser")
            # Try common selectors for result links
            selectors = ["a.result__a", "a.result-link", "li.b_algo h2 a", "a[href]"]
            candidates = []
            for sel in selectors:
                items = soup.select(sel)
                if items:
                    candidates.extend(items)
                if len(candidates) >= SEARCH_RESULTS_TO_FETCH:
                    break
            if not candidates:
                candidates = soup.find_all('a', href=True)

            for a in candidates:
                href = a.get('href')
                if not href:
                    continue
                # Handle several redirect forms: Google-style '/url?q=',
                # DuckDuckGo 'uddg' (e.g. /l/?kh=1&uddg=<encoded>), and
                # other query-based redirect parameters.
                if href.startswith('/url?'):
                    try:
                        from urllib.parse import parse_qs, urlparse
                        qs = parse_qs(urlparse(href).query)
                        if 'q' in qs:
                            href = qs['q'][0]
                    except Exception:
                        pass
                # DuckDuckGo sometimes uses a 'uddg' query parameter to carry
                # the target URL (encoded). Detect and extract it.
                try:
                    from urllib.parse import parse_qs, urlparse, unquote
                    parsed_href = urlparse(href)
                    q = parse_qs(parsed_href.query)
                    if 'uddg' in q and q['uddg']:
                        candidate = unquote(q['uddg'][0])
                        if candidate.startswith(('http://', 'https://')):
                            href = candidate
                except Exception:
                    pass
                if href and href.startswith(('http://', 'https://')):
                    if any(x in href.lower() for x in ['/clk?', 'ad.', 'ads.', 'doubleclick.net', 'tracking']):
                        continue
                    return normalize_url(href)
            return None

        for endpoint, label in search_endpoints:
            try:
                params = {"q": pharmacy_search} if 'bing' in endpoint or 'duckduckgo' in endpoint else {"q": pharmacy_search}
                resp = requests.get(endpoint, params=params, headers=headers, timeout=10)
                logger.info(f"{label} search status: {resp.status_code} (len={len(resp.text) if resp.text else 0})")
                resp.raise_for_status()
                candidate = extract_first_link(resp.text)
                if candidate:
                    # Resolve the candidate by following redirects and canonicalize to
                    # the site's root (scheme + netloc). This helps ensure we use the
                    # site's original main URL rather than a redirect/aggregator page.
                    try:
                        r2 = requests.get(candidate, headers=headers, timeout=10, allow_redirects=True)
                        final = r2.url if r2 and getattr(r2, 'url', None) else candidate
                        from urllib.parse import urlparse
                        p = urlparse(final)
                        canonical = f"{p.scheme}://{p.netloc}"
                        main_url = normalize_url(canonical)
                        logger.info(f"Found main URL via {label}: {main_url} (resolved from {candidate})")
                    except Exception:
                        main_url = normalize_url(candidate)
                        logger.info(f"Found main URL via {label}: {main_url}")
                    break
            except requests.exceptions.RequestException as e:
                logger.debug(f"{label} search failed: {e}")

    except Exception as e:
        logger.error(f"Search setup failed: {e}")
        main_url = None
        
    if not main_url:
        logger.warning("No main URL found")
        result["validation_checks"]["web_search"] = {"status": "Not Found", "result": "No website found"}
        # Save report to a temp directory to avoid touching project files (which
        # can trigger the server autoreload and cause the frontend to reload).
        out_dir = os.getenv('PHARMACY_OUTPUT_DIR') or tempfile.gettempdir()
        out_name = os.getenv('PHARMACY_OUTPUT_NAME') or 'pharmacy_analysis_output.json'
        out_path = os.path.join(out_dir, out_name)
        try:
            with open(out_path, "w") as f:
                json.dump(result, f, indent=2)
            logger.info(f"Saved analysis report to {out_path}")
        except Exception as _:
            # If saving fails, don't crash the flow; just log it.
            logger.debug(f"Failed to save report to {out_path}")
        return result
        
    result["pharmacy_main_url"] = main_url
    result["validation_checks"]["web_search"] = {"status": "Found", "result": main_url}
    
    # Get links to scrape
    pharmacy_links, pbm_links, pbm_main_url = select_links_for_scraping(main_url, pbm_name)
    result["website_analysis_raw"]["pharmacy_links"] = pharmacy_links
    result["website_analysis_raw"]["pbm_links"] = pbm_links
    result["pbm_main_url"] = pbm_main_url
    
    # Scrape pages
    aggregated = {"phones": set(), "emails": set(), "addresses": set(), "texts": [], "titles": []}
    all_pages = pharmacy_links + pbm_links
    
    for url in all_pages:
        page = scrape_page_for_fields(url)
        if not page:
            continue
            
        for p in page.get("phones", []):
            aggregated["phones"].add(p)
        for e in page.get("emails", []):
            aggregated["emails"].add(e)
        for a in page.get("addresses", []):
            aggregated["addresses"].add(a)
        if page.get("text"):
            aggregated["texts"].append(page["text"])
        if page.get("title"):
            aggregated["titles"].append(page["title"])
            
        result["website_analysis_raw"].setdefault("pages", []).append({
            "url": url,
            "title": page.get("title"),
            "contacts": {
                "phones": page.get("phones"),
                "emails": page.get("emails")
            },
            "addresses": page.get("addresses")
        })
    
    # Process evidence
    has_phone = bool(aggregated["phones"])
    has_email = bool(aggregated["emails"])
    has_address = bool(aggregated["addresses"])
    uses_https = main_url.startswith("https")
    
    combined_text = " ".join(aggregated["texts"]).lower()
    pbm_mentioned = pbm_name and pbm_name.lower() in combined_text
    
    # Track all addresses found and attempt matching if provided_address exists
    found_addresses = list(aggregated["addresses"])
    result["validation_checks"]["found_addresses"] = found_addresses

    # Address matching: if user provided an address, verify against found addresses
    addr_match = fuzzy_address_match(provided_address, found_addresses)
    result["validation_checks"]["address_match"] = addr_match

    geocode_target = None
    if provided_address:
        if addr_match.get("matched"):
            # Prefer the matched address found on the site for geocoding
            geocode_target = addr_match.get("matched_address")
            result["validation_checks"]["address_match"]["note"] = (
                "Provided address matched an address found on the pharmacy website."
            )
        else:
            # No match found - mark high risk but still geocode provided address
            result["validation_checks"]["address_match"]["note"] = (
                "Provided address did not match any address found on the pharmacy website."
            )
            # Mark as high risk since addresses don't match
            result["pharmacy_summary"].update({
                "score": 0,
                "anomaly_level": "High"
            })
            result["risk_score"] = 1.0
            result["confidence_score"] = 0.0
            # Still geocode the provided address for comparison
            geocode_target = provided_address
    else:
        # No provided address: fall back to the longest address found on the site
        if aggregated["addresses"]:
            geocode_target = sorted(aggregated["addresses"], key=len, reverse=True)[0]

    # Geocode if we have a target
    if geocode_target:
        logger.info(f"Geocoding: {geocode_target}")
        geocode_info = geocode_address_gcp(geocode_target)
        
        if geocode_info and geocode_info.get("lat") and geocode_info.get("lon"):
            # Store both the search URL and embed URL
            result["google_map_url"] = geocode_info["google_map_url"]
            result["google_map_embed"] = geocode_info.get("google_map_embed")
            result["validation_checks"]["geocode"] = {
                "status": "Found",
                "lat": geocode_info["lat"],
                "lon": geocode_info["lon"],
                "formatted_address": geocode_info.get("formatted_address"),
                "result": geocode_info
            }

            # Check street view
            sv = check_street_view(geocode_info["lat"], geocode_info["lon"])
            result["validation_checks"]["street_view"] = sv
            
            logger.info(f"Geocoding successful: {geocode_info.get('formatted_address')} [{geocode_info['lat']}, {geocode_info['lon']}]")
        else:
            logger.warning("Geocoding failed - no valid coordinates returned")
            result["validation_checks"]["geocode"] = {
                "status": "Failed",
                "error": "Could not geocode address",
                "target_address": geocode_target
            }
    
    # Building type
    building = infer_building_type_from_text(" ".join(aggregated["titles"] + aggregated["texts"][:1]))
    result["validation_checks"]["building_type"] = building
    
    # Risk scoring
    risk_score = 0.5  # base
    if has_address:
        risk_score -= 0.15
    if has_phone:
        risk_score -= 0.1
    if has_email:
        risk_score -= 0.05
    if uses_https:
        risk_score -= 0.05
    if pbm_mentioned:
        risk_score -= 0.1
    risk_score = max(0.0, min(1.0, risk_score))
    
    # Update summary
    result["pharmacy_summary"].update({
        "score": int((1 - risk_score) * 100),
        "anomaly_level": "Low" if risk_score < 0.3 else "Medium" if risk_score < 0.6 else "High"
    })
    
    result["risk_score"] = risk_score
    result["confidence_score"] = 1.0 - risk_score
    
    # Save report to temp directory to avoid triggering autoreload/watchers.
    out_dir = os.getenv('PHARMACY_OUTPUT_DIR') or tempfile.gettempdir()
    out_name = os.getenv('PHARMACY_OUTPUT_NAME') or 'pharmacy_analysis_output.json'
    out_path = os.path.join(out_dir, out_name)
    try:
        with open(out_path, "w") as f:
            json.dump(result, f, indent=2)
        logger.info(f"Saved analysis report to {out_path}")
    except Exception:
        logger.debug(f"Failed to save report to {out_path}")
        
    return result

def main():
    """CLI entry point"""
    print("Pharmacy / PBM Website Investigator")
    pharmacy = input("Enter Pharmacy Name (required): ").strip()
    if not pharmacy:
        print("Pharmacy name required")
        return
        
    pbm = input("Enter PBM Name (optional): ").strip() or None
    addr = input("Enter Pharmacy Address (optional, helps matching): ").strip() or None
    
    out = analyze_pharmacy(pharmacy, pbm, addr)
    
    print("\n==== SUMMARY ====\n")
    print(f"Pharmacy main URL: {out.get('pharmacy_main_url')}")
    print(f"PBM main URL: {out.get('pbm_main_url', 'None')}")
    
    anomaly = out["pharmacy_summary"]["anomaly_level"]
    print(f"Legitimacy: {'Likely Legitimate' if anomaly == 'Low' else 'Likely Fraudulent / High Risk' if anomaly == 'High' else 'Unclear / Medium Risk'}")
    print(f"Risk score: {out.get('risk_score')} (0 low - 1 high)")
    print(f"Confidence score: {out.get('confidence_score')} (0 low - 1 high)")
    
    if out.get("validation_checks", {}).get("geocode"):
        geo = out["validation_checks"]["geocode"]
        print(f"\nGeocoding Results:")
        print(f"Formatted Address: {geo.get('formatted_address')}")
        print(f"Coordinates: {geo.get('lat')}, {geo.get('lon')}")
        print(f"Google Maps: {geo.get('google_map_url')}")
        
        sv = out.get("validation_checks", {}).get("street_view", {})
        if sv.get("status") == "Available":
            print(f"Street View Available: Yes")
            print(f"Street View URL: {sv.get('result')}")
    
    print("\nEvidence bullets:")
    contact_info = out.get("validation_checks", {}).get("contact_info", {})
    
    if not contact_info.get("addresses"):
        print(" - No address-like text found on pharmacy pages.")
    if not contact_info.get("phones"):
        print(" - No phone numbers found on pharmacy pages.")
    if not contact_info.get("emails"):
        print(" - No emails found on pharmacy pages.")
        
    if pbm and out.get("pbm_main_url"):
        print(f" - PBM '{pbm}' website found: {out['pbm_main_url']}")
    elif pbm:
        print(f" - PBM '{pbm}' website not found")
        
    if not out.get("pharmacy_main_url", "").startswith("https"):
        print(" - Main pharmacy site does not appear to use HTTPS")
        
    print("\nFull report saved to pharmacy_analysis_output.json")

if __name__ == "__main__":
    main()