"""
Implementation Planning for Infrastructure Solutions
Enterprise-grade planning with project management, resource allocation, and timeline optimization
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
import logging
import asyncio
import json
import uuid
from pathlib import Path

from loguru import logger
from database.models import InfrastructureIssue, AnalysisResult
from solutions.solution_generator import Solution, SolutionType

class PhaseType(Enum):
    """Types of implementation phases."""
    PLANNING = "planning"
    DESIGN = "design"
    PERMITTING = "permitting"
    CONSTRUCTION = "construction"
    TESTING = "testing"
    DEPLOYMENT = "deployment"
    MONITORING = "monitoring"

class ResourceType(Enum):
    """Types of resources needed for implementation."""
    HUMAN = "human"
    MATERIAL = "material"
    EQUIPMENT = "equipment"
    FINANCIAL = "financial"
    TECHNICAL = "technical"
    REGULATORY = "regulatory"

class RiskLevel(Enum):
    """Risk levels for implementation."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class ImplementationPhase:
    """Represents an implementation phase."""
    phase_id: str
    name: str
    phase_type: PhaseType
    description: str
    duration_days: int
    dependencies: List[str] = field(default_factory=list)  # List of phase IDs
    resources_required: Dict[ResourceType, float] = field(default_factory=dict)
    cost_estimate: float = 0.0
    risk_level: RiskLevel = RiskLevel.MEDIUM
    deliverables: List[str] = field(default_factory=list)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: str = "planned"  # planned, in_progress, completed, delayed, cancelled

@dataclass
class ResourceRequirement:
    """Represents a resource requirement."""
    resource_id: str
    name: str
    resource_type: ResourceType
    quantity: float
    unit: str
    cost_per_unit: float = 0.0
    availability: str = "available"  # available, limited, unavailable
    supplier: str = ""
    lead_time_days: int = 0
    notes: str = ""

@dataclass
class ImplementationPlan:
    """Complete implementation plan for a solution."""
    plan_id: str
    solution_id: str
    name: str
    description: str
    
    # Phases and timeline
    phases: List[ImplementationPhase] = field(default_factory=list)
    total_duration_days: int = 0
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    
    # Resources and costs
    resources: List[ResourceRequirement] = field(default_factory=list)
    total_cost: float = 0.0
    cost_breakdown: Dict[str, float] = field(default_factory=dict)
    
    # Risk and quality
    risk_assessment: Dict[str, Any] = field(default_factory=dict)
    quality_metrics: Dict[str, Any] = field(default_factory=dict)
    
    # Stakeholders and communication
    stakeholders: List[str] = field(default_factory=list)
    communication_plan: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    planner: str = ""
    approval_status: str = "draft"  # draft, pending, approved, rejected
    
    def __post_init__(self):
        """Calculate derived metrics."""
        if self.phases:
            self._calculate_timeline()
            self._calculate_costs()
    
    def _calculate_timeline(self):
        """Calculate project timeline based on phases and dependencies."""
        # Simple timeline calculation (can be enhanced with critical path analysis)
        total_duration = 0
        for phase in self.phases:
            total_duration += phase.duration_days
        
        self.total_duration_days = total_duration
        
        if self.start_date:
            self.end_date = self.start_date + timedelta(days=total_duration)
    
    def _calculate_costs(self):
        """Calculate total costs from phases and resources."""
        total_cost = 0
        cost_breakdown = {}
        
        # Phase costs
        for phase in self.phases:
            total_cost += phase.cost_estimate
            cost_breakdown[phase.name] = phase.cost_estimate
        
        # Resource costs
        for resource in self.resources:
            resource_cost = resource.quantity * resource.cost_per_unit
            total_cost += resource_cost
            cost_breakdown[resource.name] = resource_cost
        
        self.total_cost = total_cost
        self.cost_breakdown = cost_breakdown

class ImplementationPlanner:
    """
    Comprehensive implementation planning for infrastructure solutions.
    
    Features:
    - Phase-based project planning
    - Resource allocation and optimization
    - Risk assessment and mitigation
    - Timeline optimization
    - Stakeholder management
    - Quality assurance planning
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the implementation planner.
        
        Args:
            config: Configuration dictionary with planning parameters
        """
        self.config = config
        self.plans: List[ImplementationPlan] = []
        
        # Planning parameters
        self.default_phase_durations = config.get("default_phase_durations", {})
        self.resource_cost_estimates = config.get("resource_cost_estimates", {})
        self.risk_assessment_criteria = config.get("risk_assessment_criteria", {})
        
        # Templates and best practices
        self.phase_templates = self._load_phase_templates()
        self.resource_templates = self._load_resource_templates()
        
        logger.info("Implementation Planner initialized successfully")
    
    def create_implementation_plan(self, solution: Solution, start_date: Optional[datetime] = None) -> ImplementationPlan:
        """
        Create a comprehensive implementation plan for a solution.
        
        Args:
            solution: Solution to plan implementation for
            start_date: Optional start date for the project
            
        Returns:
            ImplementationPlan with complete planning details
        """
        try:
            logger.info(f"Creating implementation plan for solution: {solution.solution_id}")
            
            # Generate plan ID
            plan_id = str(uuid.uuid4())
            
            # Create phases based on solution type
            phases = self._create_phases_for_solution(solution)
            
            # Estimate resources
            resources = self._estimate_resources_for_solution(solution, phases)
            
            # Assess risks
            risk_assessment = self._assess_implementation_risks(solution, phases)
            
            # Create plan
            plan = ImplementationPlan(
                plan_id=plan_id,
                solution_id=solution.solution_id,
                name=f"Implementation Plan for {solution.name}",
                description=f"Comprehensive implementation plan for {solution.name}",
                phases=phases,
                resources=resources,
                risk_assessment=risk_assessment,
                start_date=start_date or datetime.now(timezone.utc)
            )
            
            # Store plan
            self.plans.append(plan)
            
            logger.info(f"Implementation plan created: {plan_id}")
            return plan
            
        except Exception as e:
            logger.error(f"Failed to create implementation plan for solution {solution.solution_id}: {e}")
            raise
    
    def _create_phases_for_solution(self, solution: Solution) -> List[ImplementationPhase]:
        """Create implementation phases for a solution."""
        phases = []
        
        # Base phases for all solutions
        base_phases = [
            ("Planning", PhaseType.PLANNING, 30, "Project planning and preparation"),
            ("Design", PhaseType.DESIGN, 45, "Detailed design and engineering"),
            ("Permitting", PhaseType.PERMITTING, 60, "Regulatory approvals and permits"),
            ("Construction", PhaseType.CONSTRUCTION, 180, "Physical implementation"),
            ("Testing", PhaseType.TESTING, 30, "Testing and validation"),
            ("Deployment", PhaseType.DEPLOYMENT, 15, "Final deployment and handover"),
            ("Monitoring", PhaseType.MONITORING, 365, "Ongoing monitoring and maintenance")
        ]
        
        # Adjust phases based on solution type
        if solution.solution_type == SolutionType.SMART_TECHNOLOGY:
            # Smart technology solutions need more design and testing time
            base_phases[1] = ("Design", PhaseType.DESIGN, 90, "Detailed design and engineering")
            base_phases[4] = ("Testing", PhaseType.TESTING, 60, "Testing and validation")
        elif solution.solution_type == SolutionType.GREEN_INFRASTRUCTURE:
            # Green infrastructure needs more permitting time
            base_phases[2] = ("Permitting", PhaseType.PERMITTING, 90, "Regulatory approvals and permits")
        elif solution.solution_type == SolutionType.CITIZEN_ENGAGEMENT:
            # Citizen engagement needs more planning and monitoring
            base_phases[0] = ("Planning", PhaseType.PLANNING, 60, "Project planning and preparation")
            base_phases[6] = ("Monitoring", PhaseType.MONITORING, 730, "Ongoing monitoring and maintenance")
        
        # Create phase objects
        for i, (name, phase_type, duration, description) in enumerate(base_phases):
            phase = ImplementationPhase(
                phase_id=str(uuid.uuid4()),
                name=name,
                phase_type=phase_type,
                description=description,
                duration_days=duration,
                dependencies=[phases[-1].phase_id] if phases else [],
                cost_estimate=solution.estimated_cost * (duration / 365) * 0.8,  # Rough cost estimate
                risk_level=self._assess_phase_risk(phase_type, solution)
            )
            phases.append(phase)
        
        return phases
    
    def _estimate_resources_for_solution(self, solution: Solution, phases: List[ImplementationPhase]) -> List[ResourceRequirement]:
        """Estimate resources needed for solution implementation."""
        resources = []
        
        # Human resources
        human_resources = [
            ("Project Manager", ResourceType.HUMAN, 1, "person", 100000, "available", "", 0),
            ("Engineer", ResourceType.HUMAN, 2, "person", 80000, "available", "", 0),
            ("Technician", ResourceType.HUMAN, 3, "person", 60000, "available", "", 0),
            ("Quality Assurance", ResourceType.HUMAN, 1, "person", 70000, "available", "", 0)
        ]
        
        for name, resource_type, quantity, unit, cost_per_unit, availability, supplier, lead_time in human_resources:
            resource = ResourceRequirement(
                resource_id=str(uuid.uuid4()),
                name=name,
                resource_type=resource_type,
                quantity=quantity,
                unit=unit,
                cost_per_unit=cost_per_unit,
                availability=availability,
                supplier=supplier,
                lead_time_days=lead_time
            )
            resources.append(resource)
        
        # Material resources (basic estimate)
        material_cost = solution.estimated_cost * 0.4
        material_resource = ResourceRequirement(
            resource_id=str(uuid.uuid4()),
            name="Construction Materials",
            resource_type=ResourceType.MATERIAL,
            quantity=1,
            unit="lot",
            cost_per_unit=material_cost,
            availability="available"
        )
        resources.append(material_resource)
        
        # Equipment resources
        equipment_cost = solution.estimated_cost * 0.2
        equipment_resource = ResourceRequirement(
            resource_id=str(uuid.uuid4()),
            name="Construction Equipment",
            resource_type=ResourceType.EQUIPMENT,
            quantity=1,
            unit="lot",
            cost_per_unit=equipment_cost,
            availability="available"
        )
        resources.append(equipment_resource)
        
        return resources
    
    def _assess_implementation_risks(self, solution: Solution, phases: List[ImplementationPhase]) -> Dict[str, Any]:
        """Assess implementation risks for the solution."""
        risk_assessment = {
            "overall_risk_level": "medium",
            "risk_factors": [],
            "mitigation_strategies": [],
            "contingency_plans": []
        }
        
        # Assess risks based on solution characteristics
        if solution.implementation_complexity > 0.7:
            risk_assessment["overall_risk_level"] = "high"
            risk_assessment["risk_factors"].append({
                "factor": "High Implementation Complexity",
                "probability": "high",
                "impact": "high",
                "description": "Solution has high implementation complexity"
            })
            risk_assessment["mitigation_strategies"].append("Phased implementation approach")
            risk_assessment["contingency_plans"].append("Additional buffer time and resources")
        
        if solution.timeline_months > 24:
            risk_assessment["risk_factors"].append({
                "factor": "Long Timeline",
                "probability": "medium",
                "impact": "medium",
                "description": "Long implementation timeline increases risk of delays"
            })
            risk_assessment["mitigation_strategies"].append("Regular milestone reviews and progress tracking")
        
        # Assess phase-specific risks
        for phase in phases:
            if phase.risk_level == RiskLevel.HIGH:
                risk_assessment["risk_factors"].append({
                    "factor": f"High Risk Phase: {phase.name}",
                    "probability": "high",
                    "impact": "medium",
                    "description": f"Phase {phase.name} has high risk level"
                })
        
        return risk_assessment
    
    def _assess_phase_risk(self, phase_type: PhaseType, solution: Solution) -> RiskLevel:
        """Assess risk level for a specific phase."""
        if phase_type == PhaseType.PERMITTING:
            return RiskLevel.HIGH  # Permitting is often high risk
        elif phase_type == PhaseType.CONSTRUCTION:
            if solution.implementation_complexity > 0.6:
                return RiskLevel.HIGH
            else:
                return RiskLevel.MEDIUM
        elif phase_type == PhaseType.TESTING:
            if solution.solution_type == SolutionType.SMART_TECHNOLOGY:
                return RiskLevel.MEDIUM  # Smart tech needs thorough testing
            else:
                return RiskLevel.LOW
        else:
            return RiskLevel.LOW
    
    def _load_phase_templates(self) -> Dict[str, Any]:
        """Load phase templates for different solution types."""
        return {
            "road_repair": {
                "planning": 20,
                "design": 30,
                "permitting": 45,
                "construction": 120,
                "testing": 15,
                "deployment": 10,
                "monitoring": 365
            },
            "smart_technology": {
                "planning": 45,
                "design": 90,
                "permitting": 30,
                "construction": 60,
                "testing": 90,
                "deployment": 30,
                "monitoring": 730
            }
        }
    
    def _load_resource_templates(self) -> Dict[str, Any]:
        """Load resource templates for different solution types."""
        return {
            "road_repair": {
                "materials": 0.6,
                "labor": 0.3,
                "equipment": 0.1
            },
            "smart_technology": {
                "hardware": 0.4,
                "software": 0.3,
                "integration": 0.2,
                "training": 0.1
            }
        }
    
    def optimize_timeline(self, plan: ImplementationPlan) -> ImplementationPlan:
        """Optimize the implementation timeline."""
        try:
            logger.info(f"Optimizing timeline for plan: {plan.plan_id}")
            
            # Simple optimization: reduce durations for non-critical phases
            for phase in plan.phases:
                if phase.phase_type in [PhaseType.PLANNING, PhaseType.DESIGN]:
                    # Reduce planning and design time by 20% if possible
                    phase.duration_days = max(int(phase.duration_days * 0.8), 15)
                elif phase.phase_type == PhaseType.MONITORING:
                    # Reduce initial monitoring period
                    phase.duration_days = min(phase.duration_days, 180)
            
            # Recalculate timeline
            plan._calculate_timeline()
            
            logger.info(f"Timeline optimization completed for plan: {plan.plan_id}")
            return plan
            
        except Exception as e:
            logger.error(f"Failed to optimize timeline for plan {plan.plan_id}: {e}")
            raise
    
    def get_plan_by_id(self, plan_id: str) -> Optional[ImplementationPlan]:
        """Get implementation plan by ID."""
        for plan in self.plans:
            if plan.plan_id == plan_id:
                return plan
        return None
    
    def get_plans_for_solution(self, solution_id: str) -> List[ImplementationPlan]:
        """Get all implementation plans for a solution."""
        return [plan for plan in self.plans if plan.solution_id == solution_id]
    
    def export_plan(self, plan: ImplementationPlan, format: str = "json") -> str:
        """Export implementation plan to specified format."""
        try:
            if format.lower() == "json":
                return json.dumps(plan.__dict__, default=str, indent=2)
            else:
                raise ValueError(f"Unsupported format: {format}")
        except Exception as e:
            logger.error(f"Failed to export plan: {e}")
            raise
    
    def cleanup(self):
        """Clean up resources."""
        try:
            # Clear plans
            self.plans.clear()
            logger.info("Implementation Planner cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
