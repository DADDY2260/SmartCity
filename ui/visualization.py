"""
Data Visualization for City Network Monitor
Interactive charts, graphs, and visual analytics for infrastructure data
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
import logging
import json

from loguru import logger

class DataVisualizer:
    """
    Data visualization component for the City Network Monitor.
    
    Features:
    - Interactive charts and graphs
    - Real-time data visualization
    - Geographic data mapping
    - Performance trend analysis
    - Customizable dashboards
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the data visualizer.
        
        Args:
            config: Configuration dictionary with visualization parameters
        """
        self.config = config
        self.chart_types = []
        self.active_visualizations = {}
        self.chart_data = {}
        
        # Visualization configuration
        self.default_chart_type = config.get("default_chart_type", "line")
        self.max_charts = config.get("max_charts", 20)
        self.refresh_interval = config.get("refresh_interval", 60)  # seconds
        
        # Initialize visualization components
        self._initialize_components()
        
        logger.info("Data Visualizer initialized successfully")
    
    def _initialize_components(self):
        """Initialize visualization components."""
        try:
            # Available chart types
            self.chart_types = [
                "line", "bar", "pie", "scatter", "area", "heatmap",
                "bubble", "radar", "gauge", "funnel", "tree", "sankey"
            ]
            
            # Default visualizations
            self.active_visualizations = {
                "infrastructure_overview": "bar",
                "performance_trends": "line",
                "issue_distribution": "pie",
                "geographic_data": "map"
            }
            
            logger.info("Visualization components initialized")
            
        except Exception as e:
            logger.warning(f"Failed to initialize visualization components: {e}")
    
    def create_chart(self, chart_id: str, chart_type: str, data: Dict[str, Any], 
                    options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create a new chart visualization.
        
        Args:
            chart_id: Unique identifier for the chart
            chart_type: Type of chart to create
            data: Data to visualize
            options: Chart configuration options
            
        Returns:
            Chart configuration dictionary
        """
        try:
            if chart_type not in self.chart_types:
                raise ValueError(f"Unsupported chart type: {chart_type}")
            
            if len(self.active_visualizations) >= self.max_charts:
                raise ValueError("Maximum number of charts reached")
            
            # Create chart configuration
            chart_config = {
                "id": chart_id,
                "type": chart_type,
                "data": data,
                "options": options or self._get_default_options(chart_type),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "last_updated": datetime.now(timezone.utc).isoformat()
            }
            
            # Store chart
            self.active_visualizations[chart_id] = chart_type
            self.chart_data[chart_id] = chart_config
            
            logger.info(f"Chart created: {chart_id} ({chart_type})")
            return chart_config
            
        except Exception as e:
            logger.error(f"Failed to create chart {chart_id}: {e}")
            raise
    
    def _get_default_options(self, chart_type: str) -> Dict[str, Any]:
        """Get default options for a chart type."""
        base_options = {
            "responsive": True,
            "maintainAspectRatio": False,
            "animation": True
        }
        
        if chart_type == "line":
            base_options.update({
                "scales": {
                    "x": {"type": "time", "time": {"unit": "day"}},
                    "y": {"beginAtZero": True}
                }
            })
        elif chart_type == "bar":
            base_options.update({
                "scales": {
                    "x": {"beginAtZero": True},
                    "y": {"beginAtZero": True}
                }
            })
        elif chart_type == "pie":
            base_options.update({
                "plugins": {
                    "legend": {"position": "right"}
                }
            })
        
        return base_options
    
    def update_chart_data(self, chart_id: str, new_data: Dict[str, Any]) -> bool:
        """Update data for an existing chart."""
        try:
            if chart_id not in self.chart_data:
                logger.warning(f"Chart {chart_id} not found")
                return False
            
            # Update chart data
            self.chart_data[chart_id]["data"] = new_data
            self.chart_data[chart_id]["last_updated"] = datetime.now(timezone.utc).isoformat()
            
            logger.info(f"Chart data updated: {chart_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update chart data for {chart_id}: {e}")
            return False
    
    def get_chart(self, chart_id: str) -> Optional[Dict[str, Any]]:
        """Get chart configuration by ID."""
        return self.chart_data.get(chart_id)
    
    def get_all_charts(self) -> List[Dict[str, Any]]:
        """Get all active charts."""
        return list(self.chart_data.values())
    
    def remove_chart(self, chart_id: str) -> bool:
        """Remove a chart visualization."""
        try:
            if chart_id in self.active_visualizations:
                del self.active_visualizations[chart_id]
                del self.chart_data[chart_id]
                logger.info(f"Chart removed: {chart_id}")
                return True
            else:
                logger.warning(f"Chart {chart_id} not found")
                return False
                
        except Exception as e:
            logger.error(f"Failed to remove chart {chart_id}: {e}")
            return False
    
    def create_infrastructure_overview_chart(self) -> Dict[str, Any]:
        """Create infrastructure overview chart."""
        try:
            data = {
                "labels": ["Roads", "Bridges", "Street Lights", "Traffic Signals", "Drainage"],
                "datasets": [{
                    "label": "Total Issues",
                    "data": [45, 12, 28, 15, 22],
                    "backgroundColor": [
                        "rgba(255, 99, 132, 0.8)",
                        "rgba(54, 162, 235, 0.8)",
                        "rgba(255, 206, 86, 0.8)",
                        "rgba(75, 192, 192, 0.8)",
                        "rgba(153, 102, 255, 0.8)"
                    ]
                }]
            }
            
            return self.create_chart(
                "infrastructure_overview",
                "bar",
                data,
                {"title": "Infrastructure Issues by Category"}
            )
            
        except Exception as e:
            logger.error(f"Failed to create infrastructure overview chart: {e}")
            raise
    
    def create_performance_trends_chart(self) -> Dict[str, Any]:
        """Create performance trends chart."""
        try:
            data = {
                "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
                "datasets": [{
                    "label": "Response Time (ms)",
                    "data": [120, 95, 85, 78, 65, 58],
                    "borderColor": "rgba(75, 192, 192, 1)",
                    "backgroundColor": "rgba(75, 192, 192, 0.2)",
                    "tension": 0.4
                }]
            }
            
            return self.create_chart(
                "performance_trends",
                "line",
                data,
                {"title": "System Performance Trends"}
            )
            
        except Exception as e:
            logger.error(f"Failed to create performance trends chart: {e}")
            raise
    
    def create_issue_distribution_chart(self) -> Dict[str, Any]:
        """Create issue distribution chart."""
        try:
            data = {
                "labels": ["Critical", "High", "Medium", "Low"],
                "datasets": [{
                    "label": "Issue Count",
                    "data": [8, 25, 67, 45],
                    "backgroundColor": [
                        "rgba(255, 99, 132, 0.8)",
                        "rgba(255, 159, 64, 0.8)",
                        "rgba(255, 205, 86, 0.8)",
                        "rgba(75, 192, 192, 0.8)"
                    ]
                }]
            }
            
            return self.create_chart(
                "issue_distribution",
                "pie",
                data,
                {"title": "Issue Distribution by Severity"}
            )
            
        except Exception as e:
            logger.error(f"Failed to create issue distribution chart: {e}")
            raise
    
    def export_chart_data(self, chart_id: str, format: str = "json") -> str:
        """Export chart data to specified format."""
        try:
            chart = self.get_chart(chart_id)
            if not chart:
                raise ValueError(f"Chart {chart_id} not found")
            
            if format.lower() == "json":
                return json.dumps(chart, default=str, indent=2)
            else:
                raise ValueError(f"Unsupported format: {format}")
                
        except Exception as e:
            logger.error(f"Failed to export chart data: {e}")
            raise
    
    def get_visualization_summary(self) -> Dict[str, Any]:
        """Get summary of all visualizations."""
        try:
            return {
                "total_charts": len(self.active_visualizations),
                "chart_types": list(set(self.active_visualizations.values())),
                "available_types": self.chart_types,
                "last_updated": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get visualization summary: {e}")
            return {"error": str(e)}
    
    def cleanup(self):
        """Clean up visualization resources."""
        try:
            # Clear data
            self.active_visualizations.clear()
            self.chart_data.clear()
            logger.info("Data Visualizer cleanup completed")
        except Exception as e:
            logger.error(f"Error during visualization cleanup: {e}")
