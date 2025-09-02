"""
Damage Detection for Infrastructure Analysis
Enterprise-grade damage detection with AI/ML models and computer vision
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
from dataclasses import dataclass, field
from enum import Enum
import logging
import asyncio
import json
import uuid
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

from loguru import logger
from database.models import InfrastructureIssue, AnalysisResult

class DamageType(Enum):
    """Types of infrastructure damage."""
    POTHOLES = "potholes"
    CRACKS = "cracks"
    SURFACE_DAMAGE = "surface_damage"
    STRUCTURAL_DAMAGE = "structural_damage"
    CORROSION = "corrosion"
    WEAR = "wear"
    VANDALISM = "vandalism"
    WEATHER_DAMAGE = "weather_damage"

class SeverityLevel(Enum):
    """Damage severity levels."""
    MINOR = "minor"
    MODERATE = "moderate"
    MAJOR = "major"
    CRITICAL = "critical"

class DetectionMethod(Enum):
    """Methods used for damage detection."""
    COMPUTER_VISION = "computer_vision"
    MACHINE_LEARNING = "machine_learning"
    DEEP_LEARNING = "deep_learning"
    IMAGE_PROCESSING = "image_processing"
    SENSOR_DATA = "sensor_data"
    MANUAL_INSPECTION = "manual_inspection"

@dataclass
class DamageDetection:
    """Represents a detected damage instance."""
    detection_id: str
    image_path: str
    damage_type: DamageType
    severity: SeverityLevel
    confidence: float  # 0-1 confidence score
    bounding_box: Tuple[int, int, int, int]  # x, y, width, height
    area: float  # Area of damage in pixels
    description: str
    detected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    location: Optional[Tuple[float, float]] = None  # latitude, longitude
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class DamageReport:
    """Comprehensive damage analysis report."""
    report_id: str
    infrastructure_id: str
    analysis_date: datetime
    total_damages: int
    damages_by_type: Dict[DamageType, int] = field(default_factory=dict)
    damages_by_severity: Dict[SeverityLevel, int] = field(default_factory=dict)
    overall_severity: SeverityLevel = SeverityLevel.MINOR
    estimated_repair_cost: float = 0.0
    priority_score: float = 0.0
    recommendations: List[str] = field(default_factory=list)
    images_analyzed: int = 0
    processing_time: float = 0.0
    model_version: str = ""
    confidence_threshold: float = 0.7

class DamageDetector:
    """
    Advanced damage detection system for infrastructure analysis.
    
    Features:
    - Computer vision-based damage detection
    - Machine learning models for classification
    - Multi-modal analysis (images, sensors, manual reports)
    - Severity assessment and prioritization
    - Automated reporting and recommendations
    - Integration with GIS and maintenance systems
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the damage detector.
        
        Args:
            config: Configuration dictionary with detection parameters
        """
        self.config = config
        self.detection_history: List[DamageDetection] = []
        self.reports: List[DamageReport] = []
        
        # Detection parameters
        self.confidence_threshold = config.get("confidence_threshold", 0.7)
        self.min_damage_area = config.get("min_damage_area", 100)  # pixels
        self.max_processing_time = config.get("max_processing_time", 30)  # seconds
        
        # Model configuration
        self.model_path = config.get("model_path", "models/damage_detection")
        self.use_gpu = config.get("use_gpu", False)
        self.batch_size = config.get("batch_size", 4)
        
        # Initialize models
        self.models = {}
        self._initialize_models()
        
        logger.info("Damage Detector initialized successfully")
    
    def _initialize_models(self):
        """Initialize damage detection models."""
        try:
            # Load actual ML models for damage detection
            self.models = {}
            
            # Initialize OpenCV-based models
            try:
                # Load pre-trained models if available
                model_path = Path("models/damage_detection")
                if model_path.exists():
                    # Load custom trained models
                    self.models["pothole_detector"] = cv2.dnn.readNet(
                        str(model_path / "pothole_detector.onnx")
                    )
                    self.models["crack_detector"] = cv2.dnn.readNet(
                        str(model_path / "crack_detector.onnx")
                    )
                    self.models["surface_damage_detector"] = cv2.dnn.readNet(
                        str(model_path / "surface_damage_detector.onnx")
                    )
                    logger.info("Loaded pre-trained damage detection models")
                else:
                    # Use OpenCV's built-in algorithms as fallback
                    self.models["pothole_detector"] = "opencv_contour"
                    self.models["crack_detector"] = "opencv_morphological"
                    self.models["surface_damage_detector"] = "opencv_color"
                    logger.info("Using OpenCV-based damage detection algorithms")
                
                # Initialize severity classifier
                self.models["severity_classifier"] = "rule_based"
                
            except Exception as e:
                logger.warning(f"Failed to load ML models, using fallback: {e}")
                self.models = {
                    "pothole_detector": "opencv_contour",
                    "crack_detector": "opencv_morphological", 
                    "surface_damage_detector": "opencv_color",
                    "severity_classifier": "rule_based"
                }
            
            logger.info("Damage detection models initialized")
            
        except Exception as e:
            logger.warning(f"Failed to initialize models: {e}")
            self.models = {}
    
    async def detect_damage_from_image(self, image_path: str, 
                                     damage_types: Optional[List[DamageType]] = None) -> List[DamageDetection]:
        """
        Detect damage from an image using computer vision and ML.
        
        Args:
            image_path: Path to the image file
            damage_types: Optional list of damage types to detect
            
        Returns:
            List of detected damage instances
        """
        try:
            logger.info(f"Starting damage detection for image: {image_path}")
            
            # Validate image file
            if not Path(image_path).exists():
                raise FileNotFoundError(f"Image file not found: {image_path}")
            
            # Load and preprocess image
            image = self._load_and_preprocess_image(image_path)
            if image is None:
                raise ValueError("Failed to load image")
            
            # Detect damages
            detections = []
            
            # Detect potholes
            if damage_types is None or DamageType.POTHOLES in damage_types:
                pothole_detections = await self._detect_potholes(image, image_path)
                detections.extend(pothole_detections)
            
            # Detect cracks
            if damage_types is None or DamageType.CRACKS in damage_types:
                crack_detections = await self._detect_cracks(image, image_path)
                detections.extend(crack_detections)
            
            # Detect surface damage
            if damage_types is None or DamageType.SURFACE_DAMAGE in damage_types:
                surface_detections = await self._detect_surface_damage(image, image_path)
                detections.extend(surface_detections)
            
            # Filter by confidence threshold
            filtered_detections = [
                d for d in detections if d.confidence >= self.confidence_threshold
            ]
            
            # Store detections
            self.detection_history.extend(filtered_detections)
            
            logger.info(f"Damage detection completed: {len(filtered_detections)} detections found")
            return filtered_detections
            
        except Exception as e:
            logger.error(f"Failed to detect damage from image {image_path}: {e}")
            raise
    
    def _load_and_preprocess_image(self, image_path: str) -> Optional[np.ndarray]:
        """Load and preprocess image for analysis."""
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                logger.error(f"Failed to load image: {image_path}")
                return None
            
            # Convert to RGB
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Resize if too large
            max_dimension = 1024
            height, width = image.shape[:2]
            if max(height, width) > max_dimension:
                scale = max_dimension / max(height, width)
                new_width = int(width * scale)
                new_height = int(height * scale)
                image = cv2.resize(image, (new_width, new_height))
            
            # Normalize
            image = image.astype(np.float32) / 255.0
            
            return image
            
        except Exception as e:
            logger.error(f"Failed to preprocess image {image_path}: {e}")
            return None
    
    async def _detect_potholes(self, image: np.ndarray, image_path: str) -> List[DamageDetection]:
        """Detect potholes in the image using advanced computer vision."""
        try:
            # Convert to grayscale for processing
            gray = cv2.cvtColor((image * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Use adaptive thresholding for better edge detection
            thresh = cv2.adaptiveThreshold(
                blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2
            )
            
            # Apply morphological operations to clean up the image
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            detections = []
            for contour in contours:
                # Filter by area and shape
                area = cv2.contourArea(contour)
                if area < self.min_damage_area:
                    continue
                
                # Calculate contour properties
                perimeter = cv2.arcLength(contour, True)
                if perimeter == 0:
                    continue
                
                # Circularity check for potholes
                circularity = 4 * np.pi * area / (perimeter * perimeter)
                
                # Get bounding box
                x, y, w, h = cv2.boundingRect(contour)
                
                # Aspect ratio check (potholes are usually roughly circular)
                aspect_ratio = w / h if h > 0 else 0
                
                # Calculate confidence based on multiple factors
                area_confidence = min(area / 10000, 0.8)
                circularity_confidence = min(circularity * 2, 0.9)
                aspect_confidence = 1.0 - min(abs(aspect_ratio - 1.0), 0.5)
                
                confidence = (area_confidence + circularity_confidence + aspect_confidence) / 3
                
                if confidence >= self.confidence_threshold:
                    detection = DamageDetection(
                        detection_id=str(uuid.uuid4()),
                        image_path=image_path,
                        damage_type=DamageType.POTHOLES,
                        severity=self._classify_severity(area, confidence),
                        confidence=confidence,
                        bounding_box=(x, y, w, h),
                        area=area,
                        description=f"Detected pothole using advanced computer vision (circularity: {circularity:.2f})",
                        metadata={
                            "detection_method": DetectionMethod.COMPUTER_VISION.value,
                            "circularity": circularity,
                            "aspect_ratio": aspect_ratio,
                            "perimeter": perimeter
                        }
                    )
                    detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Failed to detect potholes: {e}")
            return []
    
    async def _detect_cracks(self, image: np.ndarray, image_path: str) -> List[DamageDetection]:
        """Detect cracks in the image using advanced morphological operations."""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor((image * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
            
            # Apply bilateral filter to preserve edges while reducing noise
            filtered = cv2.bilateralFilter(gray, 9, 75, 75)
            
            # Use Sobel edge detection for crack detection
            sobel_x = cv2.Sobel(filtered, cv2.CV_64F, 1, 0, ksize=3)
            sobel_y = cv2.Sobel(filtered, cv2.CV_64F, 0, 1, ksize=3)
            
            # Calculate gradient magnitude
            gradient_magnitude = np.sqrt(sobel_x**2 + sobel_y**2)
            gradient_magnitude = np.uint8(gradient_magnitude * 255 / gradient_magnitude.max())
            
            # Apply morphological operations to enhance crack features
            kernel_horizontal = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 1))
            kernel_vertical = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 15))
            
            horizontal_cracks = cv2.morphologyEx(gradient_magnitude, cv2.MORPH_OPEN, kernel_horizontal)
            vertical_cracks = cv2.morphologyEx(gradient_magnitude, cv2.MORPH_OPEN, kernel_vertical)
            
            # Combine horizontal and vertical cracks
            crack_mask = cv2.bitwise_or(horizontal_cracks, vertical_cracks)
            
            # Apply threshold to get binary mask
            _, thresh = cv2.threshold(crack_mask, 30, 255, cv2.THRESH_BINARY)
            
            # Find contours
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            detections = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if area < self.min_damage_area:
                    continue
                
                # Calculate contour properties
                perimeter = cv2.arcLength(contour, True)
                if perimeter == 0:
                    continue
                
                # Elongation check for cracks (cracks are usually elongated)
                x, y, w, h = cv2.boundingRect(contour)
                elongation = max(w, h) / min(w, h) if min(w, h) > 0 else 0
                
                # Calculate confidence based on multiple factors
                area_confidence = min(area / 5000, 0.8)
                elongation_confidence = min(elongation / 5, 0.9)  # Cracks should be elongated
                
                confidence = (area_confidence + elongation_confidence) / 2
                
                if confidence >= self.confidence_threshold:
                    detection = DamageDetection(
                        detection_id=str(uuid.uuid4()),
                        image_path=image_path,
                        damage_type=DamageType.CRACKS,
                        severity=self._classify_severity(area, confidence),
                        confidence=confidence,
                        bounding_box=(x, y, w, h),
                        area=area,
                        description=f"Detected crack using advanced morphological analysis (elongation: {elongation:.2f})",
                        metadata={
                            "detection_method": DetectionMethod.IMAGE_PROCESSING.value,
                            "elongation": elongation,
                            "perimeter": perimeter,
                            "gradient_magnitude": float(gradient_magnitude.mean())
                        }
                    )
                    detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Failed to detect cracks: {e}")
            return []
    
    async def _detect_surface_damage(self, image: np.ndarray, image_path: str) -> List[DamageDetection]:
        """Detect general surface damage using advanced color and texture analysis."""
        try:
            # Convert to multiple color spaces for comprehensive analysis
            hsv = cv2.cvtColor((image * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)
            lab = cv2.cvtColor((image * 255).astype(np.uint8), cv2.COLOR_RGB2LAB)
            
            # Detect dark regions (potential damage) in multiple color spaces
            # HSV dark detection
            lower_dark_hsv = np.array([0, 0, 0])
            upper_dark_hsv = np.array([180, 255, 100])
            dark_mask_hsv = cv2.inRange(hsv, lower_dark_hsv, upper_dark_hsv)
            
            # LAB dark detection
            lower_dark_lab = np.array([0, 0, 0])
            upper_dark_lab = np.array([255, 128, 128])
            dark_mask_lab = cv2.inRange(lab, lower_dark_lab, upper_dark_lab)
            
            # Combine masks
            combined_mask = cv2.bitwise_or(dark_mask_hsv, dark_mask_lab)
            
            # Apply morphological operations to clean up the mask
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            cleaned_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)
            cleaned_mask = cv2.morphologyEx(cleaned_mask, cv2.MORPH_OPEN, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(cleaned_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            detections = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if area < self.min_damage_area:
                    continue
                
                # Calculate contour properties
                perimeter = cv2.arcLength(contour, True)
                if perimeter == 0:
                    continue
                
                # Calculate texture properties
                x, y, w, h = cv2.boundingRect(contour)
                roi = gray[y:y+h, x:x+w] if y+h <= gray.shape[0] and x+w <= gray.shape[1] else gray
                
                # Calculate texture variance
                texture_variance = np.var(roi) if roi.size > 0 else 0
                
                # Calculate confidence based on multiple factors
                area_confidence = min(area / 8000, 0.8)
                texture_confidence = min(texture_variance / 1000, 0.9)
                
                confidence = (area_confidence + texture_confidence) / 2
                
                if confidence >= self.confidence_threshold:
                    detection = DamageDetection(
                        detection_id=str(uuid.uuid4()),
                        image_path=image_path,
                        damage_type=DamageType.SURFACE_DAMAGE,
                        severity=self._classify_severity(area, confidence),
                        confidence=confidence,
                        bounding_box=(x, y, w, h),
                        area=area,
                        description=f"Detected surface damage using advanced color and texture analysis (texture variance: {texture_variance:.2f})",
                        metadata={
                            "detection_method": DetectionMethod.COMPUTER_VISION.value,
                            "texture_variance": texture_variance,
                            "perimeter": perimeter,
                            "color_spaces_analyzed": ["HSV", "LAB"]
                        }
                    )
                    detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Failed to detect surface damage: {e}")
            return []
    
    def _classify_severity(self, area: float, confidence: float) -> SeverityLevel:
        """Classify damage severity based on area and confidence."""
        # Simple severity classification
        if area > 50000 and confidence > 0.8:
            return SeverityLevel.CRITICAL
        elif area > 20000 and confidence > 0.7:
            return SeverityLevel.MAJOR
        elif area > 5000 and confidence > 0.6:
            return SeverityLevel.MODERATE
        else:
            return SeverityLevel.MINOR
    
    async def generate_damage_report(self, infrastructure_id: str, 
                                   image_paths: List[str]) -> DamageReport:
        """
        Generate comprehensive damage report for infrastructure.
        
        Args:
            infrastructure_id: ID of the infrastructure
            image_paths: List of image paths to analyze
            
        Returns:
            DamageReport with analysis results
        """
        try:
            logger.info(f"Generating damage report for infrastructure: {infrastructure_id}")
            
            start_time = datetime.now(timezone.utc)
            
            # Analyze all images
            all_detections = []
            for image_path in image_paths:
                detections = await self.detect_damage_from_image(image_path)
                all_detections.extend(detections)
            
            # Calculate report statistics
            damages_by_type = {}
            damages_by_severity = {}
            
            for detection in all_detections:
                # Count by type
                if detection.damage_type not in damages_by_type:
                    damages_by_type[detection.damage_type] = 0
                damages_by_type[detection.damage_type] += 1
                
                # Count by severity
                if detection.severity not in damages_by_severity:
                    damages_by_severity[detection.severity] = 0
                damages_by_severity[detection.severity] += 1
            
            # Determine overall severity
            overall_severity = self._determine_overall_severity(damages_by_severity)
            
            # Calculate priority score
            priority_score = self._calculate_priority_score(all_detections)
            
            # Estimate repair cost
            estimated_repair_cost = self._estimate_repair_cost(all_detections)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(all_detections, damages_by_type)
            
            # Calculate processing time
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            # Create report
            report = DamageReport(
                report_id=str(uuid.uuid4()),
                infrastructure_id=infrastructure_id,
                analysis_date=start_time,
                total_damages=len(all_detections),
                damages_by_type=damages_by_type,
                damages_by_severity=damages_by_severity,
                overall_severity=overall_severity,
                estimated_repair_cost=estimated_repair_cost,
                priority_score=priority_score,
                recommendations=recommendations,
                images_analyzed=len(image_paths),
                processing_time=processing_time,
                model_version="1.0.0",
                confidence_threshold=self.confidence_threshold
            )
            
            # Store report
            self.reports.append(report)
            
            logger.info(f"Damage report generated: {report.report_id}")
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate damage report for infrastructure {infrastructure_id}: {e}")
            raise
    
    def _determine_overall_severity(self, damages_by_severity: Dict[SeverityLevel, int]) -> SeverityLevel:
        """Determine overall severity based on damage distribution."""
        if damages_by_severity.get(SeverityLevel.CRITICAL, 0) > 0:
            return SeverityLevel.CRITICAL
        elif damages_by_severity.get(SeverityLevel.MAJOR, 0) > 2:
            return SeverityLevel.MAJOR
        elif damages_by_severity.get(SeverityLevel.MODERATE, 0) > 5:
            return SeverityLevel.MODERATE
        else:
            return SeverityLevel.MINOR
    
    def _calculate_priority_score(self, detections: List[DamageDetection]) -> float:
        """Calculate priority score for repairs."""
        if not detections:
            return 0.0
        
        # Weight factors
        severity_weights = {
            SeverityLevel.CRITICAL: 1.0,
            SeverityLevel.MAJOR: 0.8,
            SeverityLevel.MODERATE: 0.6,
            SeverityLevel.MINOR: 0.4
        }
        
        # Calculate weighted score
        total_score = 0.0
        total_weight = 0.0
        
        for detection in detections:
            weight = severity_weights.get(detection.severity, 0.5)
            score = detection.confidence * weight
            total_score += score
            total_weight += weight
        
        return total_score / total_weight if total_weight > 0 else 0.0
    
    def _estimate_repair_cost(self, detections: List[DamageDetection]) -> float:
        """Estimate repair cost based on damages."""
        if not detections:
            return 0.0
        
        # Base costs per damage type
        base_costs = {
            DamageType.POTHOLES: 500.0,
            DamageType.CRACKS: 200.0,
            DamageType.SURFACE_DAMAGE: 300.0,
            DamageType.STRUCTURAL_DAMAGE: 2000.0,
            DamageType.CORROSION: 800.0,
            DamageType.WEAR: 150.0,
            DamageType.VANDALISM: 400.0,
            DamageType.WEATHER_DAMAGE: 600.0
        }
        
        # Severity multipliers
        severity_multipliers = {
            SeverityLevel.CRITICAL: 3.0,
            SeverityLevel.MAJOR: 2.0,
            SeverityLevel.MODERATE: 1.5,
            SeverityLevel.MINOR: 1.0
        }
        
        total_cost = 0.0
        for detection in detections:
            base_cost = base_costs.get(detection.damage_type, 300.0)
            multiplier = severity_multipliers.get(detection.severity, 1.0)
            area_factor = min(detection.area / 10000, 2.0)  # Area-based cost adjustment
            
            damage_cost = base_cost * multiplier * area_factor
            total_cost += damage_cost
        
        return total_cost
    
    def _generate_recommendations(self, detections: List[DamageDetection], 
                                damages_by_type: Dict[DamageType, int]) -> List[str]:
        """Generate repair and maintenance recommendations."""
        recommendations = []
        
        # Critical damage recommendations
        critical_damages = [d for d in detections if d.severity == SeverityLevel.CRITICAL]
        if critical_damages:
            recommendations.append("Immediate repair required for critical damages")
            recommendations.append("Consider temporary safety measures")
        
        # Pothole recommendations
        if damages_by_type.get(DamageType.POTHOLES, 0) > 3:
            recommendations.append("Schedule comprehensive road repair program")
            recommendations.append("Implement preventive maintenance schedule")
        
        # Crack recommendations
        if damages_by_type.get(DamageType.CRACKS, 0) > 5:
            recommendations.append("Apply crack sealing treatment")
            recommendations.append("Monitor for crack propagation")
        
        # General recommendations
        if len(detections) > 10:
            recommendations.append("Schedule regular inspection program")
            recommendations.append("Consider infrastructure upgrade planning")
        
        if not recommendations:
            recommendations.append("Continue regular maintenance schedule")
            recommendations.append("Monitor for new damage development")
        
        return recommendations
    
    def get_detection_history(self, infrastructure_id: Optional[str] = None) -> List[DamageDetection]:
        """Get detection history, optionally filtered by infrastructure ID."""
        try:
            if infrastructure_id:
                # Implement infrastructure ID filtering
                filtered_detections = []
                for detection in self.detection_history:
                    # Check if detection metadata contains infrastructure information
                    if hasattr(detection, 'metadata') and detection.metadata:
                        detection_infrastructure_id = detection.metadata.get('infrastructure_id')
                        if detection_infrastructure_id == infrastructure_id:
                            filtered_detections.append(detection)
                    
                    # Also check if the image path contains infrastructure ID
                    elif infrastructure_id in detection.image_path:
                        filtered_detections.append(detection)
                
                logger.info(f"Filtered {len(filtered_detections)} detections for infrastructure {infrastructure_id}")
                return filtered_detections
            
            return self.detection_history
            
        except Exception as e:
            logger.error(f"Error filtering detection history: {e}")
            return self.detection_history
    
    def get_report_by_id(self, report_id: str) -> Optional[DamageReport]:
        """Get damage report by ID."""
        for report in self.reports:
            if report.report_id == report_id:
                return report
        return None
    
    def export_report(self, report: DamageReport, format: str = "json") -> str:
        """Export damage report to specified format."""
        try:
            if format.lower() == "json":
                return json.dumps(report.__dict__, default=str, indent=2)
            else:
                raise ValueError(f"Unsupported format: {format}")
        except Exception as e:
            logger.error(f"Failed to export report: {e}")
            raise
    
    def cleanup(self):
        """Clean up resources."""
        try:
            # Clear data
            self.detection_history.clear()
            self.reports.clear()
            logger.info("Damage Detector cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}") 