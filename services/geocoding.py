"""Geocoding services using Google Maps API"""

import os
import logging
import requests
from utils.web_utils import get_headers
from config import DEFAULT_UA

logger = logging.getLogger(__name__)

def geocode_address_gcp(address):
    if not address:
        return None
    
    from config import GCP_API_KEY
    if not GCP_API_KEY:
        logger.warning("No GCP API key found for geocoding")
        return None
    key = GCP_API_KEY

    try:
        geocode_url = "https://maps.googleapis.com/maps/api/geocode/json"
        resp = requests.get(
            geocode_url, 
            params={"address": address, "key": key},
            headers=get_headers(),
            timeout=10
        )
        resp.raise_for_status()
        data = resp.json()
        
        if data.get("status") == "OK" and data.get("results"):
            r = data["results"][0]
            try:
                lat = float(r["geometry"]["location"]["lat"])
                lon = float(r["geometry"]["location"]["lng"])
                logger.info(f"Successfully geocoded address to {lat}, {lon}")
                
                # Generate both a maps search URL and an embed URL
                maps_search = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
                maps_embed = f"https://www.google.com/maps/embed/v1/place?key={key}&q={lat},{lon}&zoom=17"
                
                return {
                    "lat": lat,
                    "lon": lon,
                    "google_map_url": maps_search,
                    "google_map_embed": maps_embed,
                    "formatted_address": r.get("formatted_address"),
                    "place_id": r.get("place_id"),
                    "confidence": 1.0
                }
            except (KeyError, ValueError) as e:
                logger.error(f"Invalid geocoding response structure: {e}")
                return None
        else:
            logger.warning(f"Geocoding failed with status: {data.get('status')} - {data.get('error_message', 'No error message')}")
    except Exception as e:
        logger.error(f"Geocoding error: {str(e)}")
    return None

def check_street_view(lat, lon):
    """Check Street View availability and get both static image and panorama data"""
    key = os.environ.get("GSV_API_KEY") or os.environ.get("GCP_API_KEY")
    if not key:
        return {"status": "Not Checked", "result": None}
        
    try:
        # First check metadata to see if Street View is available
        meta_url = "https://maps.googleapis.com/maps/api/streetview/metadata"
        resp = requests.get(
            meta_url,
            params={
                "location": f"{lat},{lon}",
                "key": key,
                "source": "outdoor"  # Prefer outdoor views
            },
            timeout=10
        )
        resp.raise_for_status()
        data = resp.json()
        
        if data.get("status") == "OK":
            # Get multiple angles for better coverage
            angles = [0, 90, 180, 270]  # Try different viewing angles
            views = []
            
            base_params = {
                "size": "800x400",
                "location": f"{lat},{lon}",
                "key": key,
                "source": "outdoor",
                "fov": "90",  # Wide view angle
                "pitch": "0"  # Straight ahead
            }
            
            for heading in angles:
                url = f"https://maps.googleapis.com/maps/api/streetview?{requests.compat.urlencode({**base_params, 'heading': str(heading)})}"
                views.append(url)
            
            # Include a static map for context
            static_map = f"https://maps.googleapis.com/maps/api/staticmap?center={lat},{lon}&zoom=17&size=800x400&key={key}&markers=color:red|{lat},{lon}"
            
            # Create a Street View embed URL
            street_view_embed = f"https://www.google.com/maps/embed/v1/streetview?key={key}&location={lat},{lon}&heading=0&pitch=0&fov=90"
            
            return {
                "status": "Available",
                "result": views[0],  # Primary view (front)
                "additional_views": views[1:],  # Other angles
                "static_map": static_map,
                "street_view_embed": street_view_embed,
                "pano_id": data.get("pano_id"),
                "location": data.get("location", {"lat": lat, "lng": lon}),
                "date": data.get("date")
            }
            
        return {
            "status": data.get("status", "Unavailable"),
            "result": None,
            "static_map": f"https://maps.googleapis.com/maps/api/staticmap?center={lat},{lon}&zoom=17&size=800x400&key={key}&markers=color:red|{lat},{lon}"
        }
    except Exception as e:
        logger.error(f"Street View check failed: {str(e)}")
        return {"status": "Error", "result": None}