"""
Geographic utilities for CNM Project
Handles location processing, geocoding, and spatial operations
"""

import re
from typing import Optional, Tuple, Dict, Any, List
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from loguru import logger

class GeoUtils:
    """
    Geographic utilities for location processing
    
    TODO: Implement the following features:
    1. Multiple geocoding services (Google, Here, OpenStreetMap)
    2. Geocoding caching and rate limiting
    3. Address standardization
    4. Coordinate validation
    5. Spatial indexing for performance
    """
    
    def __init__(self):
        """Initialize geographic utilities"""
        self.geocoder = Nominatim(user_agent="CNM-InfrastructureMonitor/1.0")
        self.cache = {}  # Simple cache for geocoding results
        
    def extract_location_from_text(self, text: str) -> Optional[str]:
        """
        Extract location information from text
        
        Args:
            text: Text to extract location from
            
        Returns:
            Extracted location string or None
        """
        # TODO: Implement more sophisticated location extraction
        # TODO: Add NLP-based location recognition
        # TODO: Support multiple location formats
        # TODO: Add location validation
        # TODO: Implement fuzzy matching
        
        # Simple keyword-based extraction
        location_keywords = [
            "street", "road", "avenue", "boulevard", "highway", "freeway",
            "lane", "drive", "way", "circle", "place", "court", "plaza",
            "sector", "area", "district", "neighborhood", "zone"
        ]
        
        text_lower = text.lower()
        words = text.split()
        
        for i, word in enumerate(words):
            if any(keyword in word.lower() for keyword in location_keywords):
                # Extract surrounding words for context
                start = max(0, i - 2)
                end = min(len(words), i + 3)
                location = " ".join(words[start:end])
                return location
        
        return None
    
    def geocode_address(self, address: str) -> Optional[Tuple[float, float]]:
        """
        Geocode an address to coordinates
        
        Args:
            address: Address to geocode
            
        Returns:
            Tuple of (latitude, longitude) or None
        """
        # TODO: Implement geocoding with multiple services
        # TODO: Add geocoding result caching
        # TODO: Implement rate limiting
        # TODO: Add error handling and retry logic
        # TODO: Support reverse geocoding
        
        try:
            # Check cache first
            if address in self.cache:
                return self.cache[address]
            
            # Geocode address
            location = self.geocoder.geocode(address)
            
            if location:
                coords = (location.latitude, location.longitude)
                self.cache[address] = coords
                return coords
            else:
                logger.warning(f"Could not geocode address: {address}")
                return None
                
        except Exception as e:
            logger.error(f"Geocoding error for {address}: {e}")
            return None
    
    def reverse_geocode(self, latitude: float, longitude: float) -> Optional[str]:
        """
        Reverse geocode coordinates to address
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            
        Returns:
            Address string or None
        """
        # TODO: Implement reverse geocoding with multiple services
        # TODO: Add result caching
        # TODO: Implement address formatting options
        # TODO: Add error handling
        # TODO: Support multiple address formats
        
        try:
            location = self.geocoder.reverse((latitude, longitude))
            return location.address if location else None
            
        except Exception as e:
            logger.error(f"Reverse geocoding error for ({latitude}, {longitude}): {e}")
            return None
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate distance between two points
        
        Args:
            lat1: Latitude of first point
            lon1: Longitude of first point
            lat2: Latitude of second point
            lon2: Longitude of second point
            
        Returns:
            Distance in kilometers
        """
        # TODO: Implement multiple distance calculation methods
        # TODO: Add distance unit options
        # TODO: Implement route distance calculation
        # TODO: Add performance optimization
        # TODO: Support different coordinate systems
        
        try:
            point1 = (lat1, lon1)
            point2 = (lat2, lon2)
            distance = geodesic(point1, point2).kilometers
            return distance
            
        except Exception as e:
            logger.error(f"Distance calculation error: {e}")
            return 0.0
    
    def is_within_radius(self, center_lat: float, center_lon: float, 
                        point_lat: float, point_lon: float, radius_km: float) -> bool:
        """
        Check if a point is within a specified radius
        
        Args:
            center_lat: Latitude of center point
            center_lon: Longitude of center point
            point_lat: Latitude of point to check
            point_lon: Longitude of point to check
            radius_km: Radius in kilometers
            
        Returns:
            True if point is within radius
        """
        # TODO: Implement efficient spatial queries
        # TODO: Add bounding box optimization
        # TODO: Support different radius shapes
        # TODO: Add performance caching
        # TODO: Implement spatial indexing
        
        distance = self.calculate_distance(center_lat, center_lon, point_lat, point_lon)
        return distance <= radius_km
    
    def validate_coordinates(self, latitude: float, longitude: float) -> bool:
        """
        Validate coordinate values
        
        Args:
            latitude: Latitude value
            longitude: Longitude value
            
        Returns:
            True if coordinates are valid
        """
        # TODO: Implement comprehensive coordinate validation
        # TODO: Add coordinate system support
        # TODO: Implement coordinate precision validation
        # TODO: Add coordinate range checking
        # TODO: Support different coordinate formats
        
        try:
            # Basic validation
            if not (-90 <= latitude <= 90):
                return False
            if not (-180 <= longitude <= 180):
                return False
            return True
            
        except Exception:
            return False
    
    def parse_coordinates(self, coord_string: str) -> Optional[Tuple[float, float]]:
        """
        Parse coordinate string to latitude and longitude
        
        Args:
            coord_string: String containing coordinates
            
        Returns:
            Tuple of (latitude, longitude) or None
        """
        # TODO: Implement multiple coordinate format parsing
        # TODO: Add coordinate format detection
        # TODO: Support different coordinate systems
        # TODO: Add coordinate validation
        # TODO: Implement coordinate normalization
        
        try:
            # Remove extra whitespace and split
            coord_string = coord_string.strip()
            
            # Try different formats
            patterns = [
                r'(-?\d+\.?\d*)\s*,\s*(-?\d+\.?\d*)',  # lat, lon
                r'(-?\d+\.?\d*)\s+(-?\d+\.?\d*)',      # lat lon
                r'lat:\s*(-?\d+\.?\d*)\s*lon:\s*(-?\d+\.?\d*)',  # lat: X lon: Y
            ]
            
            for pattern in patterns:
                match = re.search(pattern, coord_string)
                if match:
                    lat = float(match.group(1))
                    lon = float(match.group(2))
                    
                    if self.validate_coordinates(lat, lon):
                        return (lat, lon)
            
            return None
            
        except Exception as e:
            logger.error(f"Coordinate parsing error for '{coord_string}': {e}")
            return None
    
    def get_bounding_box(self, center_lat: float, center_lon: float, 
                        radius_km: float) -> Tuple[float, float, float, float]:
        """
        Get bounding box for a circular area
        
        Args:
            center_lat: Latitude of center point
            center_lon: Longitude of center point
            radius_km: Radius in kilometers
            
        Returns:
            Tuple of (min_lat, max_lat, min_lon, max_lon)
        """
        # TODO: Implement accurate bounding box calculation
        # TODO: Add different bounding box shapes
        # TODO: Implement spatial indexing optimization
        # TODO: Add coordinate system support
        # TODO: Implement bounding box validation
        
        try:
            # Approximate bounding box (simplified)
            # 1 degree latitude ≈ 111 km
            # 1 degree longitude ≈ 111 km * cos(latitude)
            
            lat_radius = radius_km / 111.0
            lon_radius = radius_km / (111.0 * abs(center_lat))
            
            min_lat = center_lat - lat_radius
            max_lat = center_lat + lat_radius
            min_lon = center_lon - lon_radius
            max_lon = center_lon + lon_radius
            
            return (min_lat, max_lat, min_lon, max_lon)
            
        except Exception as e:
            logger.error(f"Bounding box calculation error: {e}")
            return (0.0, 0.0, 0.0, 0.0)
    
    def format_address(self, address_components: Dict[str, Any]) -> str:
        """
        Format address components into a readable string
        
        Args:
            address_components: Dictionary of address components
            
        Returns:
            Formatted address string
        """
        # TODO: Implement multiple address formats
        # TODO: Add international address support
        # TODO: Implement address validation
        # TODO: Add address standardization
        # TODO: Support different address styles
        
        try:
            components = []
            
            # Add components in order of specificity
            if 'street_number' in address_components:
                components.append(address_components['street_number'])
            if 'route' in address_components:
                components.append(address_components['route'])
            if 'locality' in address_components:
                components.append(address_components['locality'])
            if 'administrative_area_level_1' in address_components:
                components.append(address_components['administrative_area_level_1'])
            if 'postal_code' in address_components:
                components.append(address_components['postal_code'])
            
            return ", ".join(components) if components else "Unknown address"
            
        except Exception as e:
            logger.error(f"Address formatting error: {e}")
            return "Unknown address" 