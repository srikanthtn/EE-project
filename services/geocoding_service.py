import googlemaps
from typing import Optional, Dict
import logging

class GeocodingService:
    def __init__(self, api_key: str):
        self.gmaps = googlemaps.Client(key=api_key)
        self.logger = logging.getLogger(__name__)

    def geocode_address(self, address: str) -> Optional[Dict]:
        """
        Enhanced geocoding with detailed location info and error handling
        """
        try:
            # Geocode the address
            geocode_result = self.gmaps.geocode(address)
            
            if not geocode_result:
                self.logger.warning(f"No geocoding results found for address: {address}")
                return None

            location = geocode_result[0]
            geometry = location.get('geometry', {})
            lat_lng = geometry.get('location', {})
            
            # Get street view metadata to check if image is available
            street_view_metadata = self.gmaps.street_view(
                location=(lat_lng.get('lat'), lat_lng.get('lng')),
                radius=50,
                source="outdoor"
            )

            has_street_view = bool(street_view_metadata)
            
            # Construct street view URL only if image exists
            street_view_url = None
            if has_street_view:
                street_view_url = (
                    "https://maps.googleapis.com/maps/api/streetview?"
                    f"size=800x400&location={lat_lng.get('lat')},{lat_lng.get('lng')}"
                    f"&key={self.gmaps.key}"
                )

            return {
                "formatted_address": location.get('formatted_address'),
                "latitude": lat_lng.get('lat'),
                "longitude": lat_lng.get('lng'),
                "place_id": location.get('place_id'),
                "location_type": geometry.get('location_type'),
                "has_street_view": has_street_view,
                "street_view_url": street_view_url,
                "address_components": location.get('address_components', []),
                "types": location.get('types', [])
            }

        except Exception as e:
            self.logger.error(f"Geocoding error for address {address}: {str(e)}")
            return {"error": str(e)}