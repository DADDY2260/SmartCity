"""
Cost-Benefit Analysis for Infrastructure Solutions
Enterprise-grade analysis with ROI calculations, risk assessment, and sustainability metrics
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

class AnalysisType(Enum):
    """Types of cost-benefit analysis."""
    FINANCIAL = "financial"
    SOCIAL = "social"
    ENVIRONMENTAL = "environmental"
    COMPREHENSIVE = "comprehensive"
    SUSTAINABILITY = "sustainability"

class TimeHorizon(Enum):
    """Analysis time horizons."""
    SHORT_TERM = "short_term"  # 1-5 years
    MEDIUM_TERM = "medium_term"  # 5-15 years
    LONG_TERM = "long_term"  # 15+ years

class RiskLevel(Enum):
    """Risk levels for analysis."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class CostItem:
    """Represents a cost component."""
    name: str
    amount: float
    currency: str = "USD"
    category: str = "general"
    timing: str = "upfront"  # upfront, recurring, maintenance
    frequency: str = "one_time"  # one_time, monthly, yearly
    risk_factor: float = 1.0  # Multiplier for cost uncertainty
    notes: str = ""

@dataclass
class BenefitItem:
    """Represents a benefit component."""
    name: str
    value: float
    currency: str = "USD"
    category: str = "general"
    timing: str = "ongoing"  # upfront, ongoing, long_term
    frequency: str = "yearly"  # one_time, monthly, yearly
    confidence: float = 0.8  # 0-1 confidence in benefit realization
    notes: str = ""

@dataclass
class RiskFactor:
    """Represents a risk factor."""
    name: str
    description: str
    probability: float  # 0-1 probability of occurrence
    impact: float  # 0-1 impact severity
    mitigation: str = ""
    contingency_cost: float = 0.0

@dataclass
class CostBenefitResult:
    """Results of cost-benefit analysis."""
    analysis_id: str
    solution_id: str
    analysis_type: AnalysisType
    time_horizon: TimeHorizon
    
    # Financial metrics
    total_cost: float = 0.0
    total_benefit: float = 0.0
    net_benefit: float = 0.0
    benefit_cost_ratio: float = 0.0
    roi_percentage: float = 0.0
    payback_period_years: float = 0.0
    
    # Risk metrics
    risk_score: float = 0.0
    risk_level: RiskLevel = RiskLevel.MEDIUM
    risk_factors: List[RiskFactor] = field(default_factory=list)
    
    # Sustainability metrics
    environmental_impact: float = 0.0
    social_impact: float = 0.0
    sustainability_score: float = 0.0
    
    # Analysis metadata
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    analyst: str = ""
    confidence_level: float = 0.8
    
    def __post_init__(self):
        """Calculate derived metrics."""
        if self.total_cost > 0:
            self.net_benefit = self.total_benefit - self.total_cost
            self.benefit_cost_ratio = self.total_benefit / self.total_cost
            self.roi_percentage = (self.net_benefit / self.total_cost) * 100
            if self.net_benefit > 0:
                self.payback_period_years = self.total_cost / (self.total_benefit / self.time_horizon_years())
        
        # Calculate risk score
        if self.risk_factors:
            self.risk_score = sum(rf.probability * rf.impact for rf in self.risk_factors) / len(self.risk_factors)
            self._set_risk_level()
    
    def time_horizon_years(self) -> int:
        """Get time horizon in years."""
        if self.time_horizon == TimeHorizon.SHORT_TERM:
            return 5
        elif self.time_horizon == TimeHorizon.MEDIUM_TERM:
            return 15
        else:
            return 25
    
    def _set_risk_level(self):
        """Set risk level based on risk score."""
        if self.risk_score < 0.25:
            self.risk_level = RiskLevel.LOW
        elif self.risk_score < 0.5:
            self.risk_level = RiskLevel.MEDIUM
        elif self.risk_score < 0.75:
            self.risk_level = RiskLevel.HIGH
        else:
            self.risk_level = RiskLevel.CRITICAL

class CostBenefitAnalyzer:
    """
    Comprehensive cost-benefit analysis for infrastructure solutions.
    
    Features:
    - Financial analysis with ROI calculations
    - Risk assessment and mitigation planning
    - Environmental and social impact analysis
    - Multi-time horizon analysis
    - Sensitivity analysis and scenario planning
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the cost-benefit analyzer.
        
        Args:
            config: Configuration dictionary with analysis parameters
        """
        self.config = config
        self.analysis_history: List[CostBenefitResult] = []
        
        # Analysis parameters
        self.discount_rate = config.get("discount_rate", 0.05)  # 5% default
        self.inflation_rate = config.get("inflation_rate", 0.02)  # 2% default
        self.risk_tolerance = config.get("risk_tolerance", 0.7)  # 0-1 scale
        
        # Cost and benefit templates
        self.cost_templates = self._load_cost_templates()
        self.benefit_templates = self._load_benefit_templates()
        
        logger.info("Cost-Benefit Analyzer initialized successfully")
    
    def analyze_solution(self, solution: Solution, analysis_type: AnalysisType = AnalysisType.COMPREHENSIVE,
                        time_horizon: TimeHorizon = TimeHorizon.MEDIUM_TERM) -> CostBenefitResult:
        """
        Perform comprehensive cost-benefit analysis for a solution.
        
        Args:
            solution: Solution to analyze
            analysis_type: Type of analysis to perform
            time_horizon: Time horizon for analysis
            
        Returns:
            CostBenefitResult with analysis results
        """
        try:
            logger.info(f"Starting {analysis_type.value} analysis for solution: {solution.solution_id}")
            
            # Generate analysis ID
            analysis_id = str(uuid.uuid4())
            
            # Perform analysis based on type
            if analysis_type == AnalysisType.FINANCIAL:
                result = self._perform_financial_analysis(solution, analysis_id, time_horizon)
            elif analysis_type == AnalysisType.SOCIAL:
                result = self._perform_social_analysis(solution, analysis_id, time_horizon)
            elif analysis_type == AnalysisType.ENVIRONMENTAL:
                result = self._perform_environmental_analysis(solution, analysis_id, time_horizon)
            elif analysis_type == AnalysisType.SUSTAINABILITY:
                result = self._perform_sustainability_analysis(solution, analysis_id, time_horizon)
            else:  # COMPREHENSIVE
                result = self._perform_comprehensive_analysis(solution, analysis_id, time_horizon)
            
            # Store in history
            self.analysis_history.append(result)
            
            logger.info(f"Analysis completed for solution: {solution.solution_id}")
            return result
            
        except Exception as e:
            logger.error(f"Analysis failed for solution {solution.solution_id}: {e}")
            raise
    
    def _perform_financial_analysis(self, solution: Solution, analysis_id: str, 
                                  time_horizon: TimeHorizon) -> CostBenefitResult:
        """Perform financial cost-benefit analysis."""
        # Calculate costs
        costs = self._calculate_solution_costs(solution, time_horizon)
        total_cost = sum(cost.amount for cost in costs)
        
        # Calculate financial benefits
        benefits = self._calculate_financial_benefits(solution, time_horizon)
        total_benefit = sum(benefit.value for benefit in benefits)
        
        # Calculate risk factors
        risk_factors = self._assess_financial_risks(solution, time_horizon)
        
        return CostBenefitResult(
            analysis_id=analysis_id,
            solution_id=solution.solution_id,
            analysis_type=AnalysisType.FINANCIAL,
            time_horizon=time_horizon,
            total_cost=total_cost,
            total_benefit=total_benefit,
            risk_factors=risk_factors
        )
    
    def _perform_social_analysis(self, solution: Solution, analysis_id: str,
                                time_horizon: TimeHorizon) -> CostBenefitResult:
        """Perform social impact analysis."""
        # Calculate social costs
        social_costs = self._calculate_social_costs(solution, time_horizon)
        total_cost = sum(cost.amount for cost in social_costs)
        
        # Calculate social benefits
        social_benefits = self._calculate_social_benefits(solution, time_horizon)
        total_benefit = sum(benefit.value for benefit in social_benefits)
        
        # Calculate social impact score
        social_impact = self._calculate_social_impact_score(solution)
        
        return CostBenefitResult(
            analysis_id=analysis_id,
            solution_id=solution.solution_id,
            analysis_type=AnalysisType.SOCIAL,
            time_horizon=time_horizon,
            total_cost=total_cost,
            total_benefit=total_benefit,
            social_impact=social_impact
        )
    
    def _perform_environmental_analysis(self, solution: Solution, analysis_id: str,
                                      time_horizon: TimeHorizon) -> CostBenefitResult:
        """Perform environmental impact analysis."""
        # Calculate environmental costs
        env_costs = self._calculate_environmental_costs(solution, time_horizon)
        total_cost = sum(cost.amount for cost in env_costs)
        
        # Calculate environmental benefits
        env_benefits = self._calculate_environmental_benefits(solution, time_horizon)
        total_benefit = sum(benefit.value for benefit in env_benefits)
        
        # Calculate environmental impact score
        environmental_impact = self._calculate_environmental_impact_score(solution)
        
        return CostBenefitResult(
            analysis_id=analysis_id,
            solution_id=solution.solution_id,
            analysis_type=AnalysisType.ENVIRONMENTAL,
            time_horizon=time_horizon,
            total_cost=total_cost,
            total_benefit=total_benefit,
            environmental_impact=environmental_impact
        )
    
    def _perform_sustainability_analysis(self, solution: Solution, analysis_id: str,
                                      time_horizon: TimeHorizon) -> CostBenefitResult:
        """Perform sustainability analysis."""
        # Perform all three analyses
        financial_result = self._perform_financial_analysis(solution, analysis_id, time_horizon)
        social_result = self._perform_social_analysis(solution, analysis_id, time_horizon)
        environmental_result = self._perform_environmental_analysis(solution, analysis_id, time_horizon)
        
        # Calculate sustainability score
        sustainability_score = (
            financial_result.benefit_cost_ratio * 0.4 +
            social_result.social_impact * 0.3 +
            environmental_result.environmental_impact * 0.3
        )
        
        return CostBenefitResult(
            analysis_id=analysis_id,
            solution_id=solution.solution_id,
            analysis_type=AnalysisType.SUSTAINABILITY,
            time_horizon=time_horizon,
            total_cost=financial_result.total_cost,
            total_benefit=financial_result.total_benefit,
            social_impact=social_result.social_impact,
            environmental_impact=environmental_result.environmental_impact,
            sustainability_score=sustainability_score
        )
    
    def _perform_comprehensive_analysis(self, solution: Solution, analysis_id: str,
                                      time_horizon: TimeHorizon) -> CostBenefitResult:
        """Perform comprehensive analysis combining all aspects."""
        # Perform sustainability analysis as base
        result = self._perform_sustainability_analysis(solution, analysis_id, time_horizon)
        result.analysis_type = AnalysisType.COMPREHENSIVE
        
        # Add additional comprehensive metrics
        result.confidence_level = self._calculate_confidence_level(solution, time_horizon)
        
        return result
    
    def _calculate_solution_costs(self, solution: Solution, time_horizon: TimeHorizon) -> List[CostItem]:
        """Calculate all costs for a solution."""
        costs = []
        
        # Upfront costs
        costs.append(CostItem(
            name="Implementation Cost",
            amount=solution.estimated_cost,
            category="implementation",
            timing="upfront"
        ))
        
        # Maintenance costs
        maintenance_cost = solution.estimated_cost * 0.05  # 5% annual maintenance
        years = self._get_time_horizon_years(time_horizon)
        
        for year in range(1, years + 1):
            costs.append(CostItem(
                name=f"Year {year} Maintenance",
                amount=maintenance_cost * (1 + self.inflation_rate) ** year,
                category="maintenance",
                timing="recurring",
                frequency="yearly"
            ))
        
        # Risk-adjusted costs
        risk_multiplier = 1 + (1 - solution.implementation_complexity) * 0.3
        for cost in costs:
            cost.amount *= risk_multiplier
        
        return costs
    
    def _calculate_financial_benefits(self, solution: Solution, time_horizon: TimeHorizon) -> List[BenefitItem]:
        """Calculate financial benefits for a solution."""
        benefits = []
        
        # Economic development benefits
        economic_benefit = solution.estimated_cost * 2.5  # 2.5x return on investment
        years = self._get_time_horizon_years(time_horizon)
        
        for year in range(1, years + 1):
            benefits.append(BenefitItem(
                name=f"Year {year} Economic Benefit",
                value=economic_benefit * (1 + self.inflation_rate) ** year,
                category="economic",
                timing="ongoing",
                frequency="yearly"
            ))
        
        # Efficiency gains
        efficiency_benefit = solution.estimated_cost * 0.3  # 30% efficiency improvement
        benefits.append(BenefitItem(
            name="Efficiency Gains",
            value=efficiency_benefit,
            category="efficiency",
            timing="ongoing",
            frequency="yearly"
        ))
        
        return benefits
    
    def _calculate_social_costs(self, solution: Solution, time_horizon: TimeHorizon) -> List[CostItem]:
        """Calculate social costs for a solution."""
        costs = []
        
        # Disruption costs
        disruption_cost = solution.estimated_cost * 0.1  # 10% disruption cost
        costs.append(CostItem(
            name="Social Disruption",
            amount=disruption_cost,
            category="social",
            timing="upfront"
        ))
        
        return costs
    
    def _calculate_social_benefits(self, solution: Solution, time_horizon: TimeHorizon) -> List[BenefitItem]:
        """Calculate social benefits for a solution."""
        benefits = []
        
        # Citizen impact benefits
        citizen_benefit = solution.citizen_impact_score * solution.estimated_cost * 3
        benefits.append(BenefitItem(
            name="Citizen Impact",
            value=citizen_benefit,
            category="social",
            timing="ongoing",
            frequency="yearly"
        ))
        
        # Quality of life improvements
        quality_benefit = solution.estimated_cost * 0.5
        benefits.append(BenefitItem(
            name="Quality of Life",
            value=quality_benefit,
            category="social",
            timing="ongoing",
            frequency="yearly"
        ))
        
        return benefits
    
    def _calculate_environmental_costs(self, solution: Solution, time_horizon: TimeHorizon) -> List[CostItem]:
        """Calculate environmental costs for a solution."""
        costs = []
        
        # Construction environmental impact
        env_cost = solution.estimated_cost * 0.15  # 15% environmental cost
        costs.append(CostItem(
            name="Environmental Impact",
            amount=env_cost,
            category="environmental",
            timing="upfront"
        ))
        
        return costs
    
    def _calculate_environmental_benefits(self, solution: Solution, time_horizon: TimeHorizon) -> List[BenefitItem]:
        """Calculate environmental benefits for a solution."""
        benefits = []
        
        # Sustainability benefits
        sustainability_benefit = solution.sustainability_score * solution.estimated_cost * 2
        benefits.append(BenefitItem(
            name="Sustainability Benefits",
            value=sustainability_benefit,
            category="environmental",
            timing="ongoing",
            frequency="yearly"
        ))
        
        return benefits
    
    def _assess_financial_risks(self, solution: Solution, time_horizon: TimeHorizon) -> List[RiskFactor]:
        """Assess financial risks for a solution."""
        risks = []
        
        # Implementation complexity risk
        complexity_risk = RiskFactor(
            name="Implementation Complexity",
            description="Risk due to high implementation complexity",
            probability=1 - solution.implementation_complexity,
            impact=0.7,
            mitigation="Phased implementation approach",
            contingency_cost=solution.estimated_cost * 0.2
        )
        risks.append(complexity_risk)
        
        # Timeline risk
        timeline_risk = RiskFactor(
            name="Timeline Risk",
            description="Risk of timeline overruns",
            probability=0.4,
            impact=0.6,
            mitigation="Buffer time in project planning",
            contingency_cost=solution.estimated_cost * 0.15
        )
        risks.append(timeline_risk)
        
        return risks
    
    def _calculate_social_impact_score(self, solution: Solution) -> float:
        """Calculate social impact score."""
        # Base score from citizen impact
        base_score = solution.citizen_impact_score
        
        # Adjust based on solution type
        if solution.solution_type in [SolutionType.CITIZEN_ENGAGEMENT, SolutionType.EDUCATION_AWARENESS]:
            base_score *= 1.2
        
        return min(base_score, 1.0)
    
    def _calculate_environmental_impact_score(self, solution: Solution) -> float:
        """Calculate environmental impact score."""
        # Base score from sustainability
        base_score = solution.sustainability_score
        
        # Adjust based on solution type
        if solution.solution_type in [SolutionType.GREEN_INFRASTRUCTURE, SolutionType.SMART_TECHNOLOGY]:
            base_score *= 1.3
        
        return min(base_score, 1.0)
    
    def _calculate_confidence_level(self, solution: Solution, time_horizon: TimeHorizon) -> float:
        """Calculate confidence level in analysis."""
        # Base confidence
        confidence = 0.8
        
        # Adjust based on data quality
        if solution.implementation_complexity < 0.5:
            confidence += 0.1
        
        # Adjust based on time horizon
        if time_horizon == TimeHorizon.SHORT_TERM:
            confidence += 0.1
        elif time_horizon == TimeHorizon.LONG_TERM:
            confidence -= 0.1
        
        return min(confidence, 1.0)
    
    def _get_time_horizon_years(self, time_horizon: TimeHorizon) -> int:
        """Get number of years for time horizon."""
        if time_horizon == TimeHorizon.SHORT_TERM:
            return 5
        elif time_horizon == TimeHorizon.MEDIUM_TERM:
            return 15
        else:
            return 25
    
    def _load_cost_templates(self) -> Dict[str, Any]:
        """Load cost templates for different solution types."""
        return {
            "road_repair": {
                "materials": 0.6,
                "labor": 0.3,
                "equipment": 0.1
            },
            "traffic_optimization": {
                "technology": 0.7,
                "installation": 0.2,
                "training": 0.1
            },
            "smart_technology": {
                "hardware": 0.5,
                "software": 0.3,
                "integration": 0.2
            }
        }
    
    def _load_benefit_templates(self) -> Dict[str, Any]:
        """Load benefit templates for different solution types."""
        return {
            "road_repair": {
                "safety_improvement": 0.4,
                "efficiency_gains": 0.3,
                "maintenance_reduction": 0.3
            },
            "traffic_optimization": {
                "time_savings": 0.5,
                "fuel_reduction": 0.3,
                "emission_reduction": 0.2
            },
            "smart_technology": {
                "automation_benefits": 0.4,
                "data_insights": 0.3,
                "predictive_maintenance": 0.3
            }
        }
    
    def get_analysis_history(self, solution_id: Optional[str] = None) -> List[CostBenefitResult]:
        """Get analysis history, optionally filtered by solution ID."""
        if solution_id:
            return [result for result in self.analysis_history if result.solution_id == solution_id]
        return self.analysis_history
    
    def export_analysis_report(self, result: CostBenefitResult, format: str = "json") -> str:
        """Export analysis result to specified format."""
        try:
            if format.lower() == "json":
                return json.dumps(result.__dict__, default=str, indent=2)
            else:
                raise ValueError(f"Unsupported format: {format}")
        except Exception as e:
            logger.error(f"Failed to export analysis report: {e}")
            raise
    
    def cleanup(self):
        """Clean up resources."""
        try:
            # Clear analysis history
            self.analysis_history.clear()
            logger.info("Cost-Benefit Analyzer cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
