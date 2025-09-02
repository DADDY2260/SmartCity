"""
Citizen Engagement for Infrastructure Solutions
Enterprise-grade engagement with communication, feedback, and participation management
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
from database.models import InfrastructureIssue, AnalysisResult, CitizenFeedback
from solutions.solution_generator import Solution, SolutionType

class EngagementType(Enum):
    """Types of citizen engagement."""
    INFORMATION = "information"
    CONSULTATION = "consultation"
    INVOLVEMENT = "involvement"
    COLLABORATION = "collaboration"
    EMPOWERMENT = "empowerment"

class CommunicationChannel(Enum):
    """Communication channels for engagement."""
    WEBSITE = "website"
    SOCIAL_MEDIA = "social_media"
    EMAIL = "email"
    SMS = "sms"
    PHONE = "phone"
    IN_PERSON = "in_person"
    NEWSLETTER = "newsletter"
    MOBILE_APP = "mobile_app"

class FeedbackStatus(Enum):
    """Status of citizen feedback."""
    RECEIVED = "received"
    ACKNOWLEDGED = "acknowledged"
    UNDER_REVIEW = "under_review"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"

@dataclass
class EngagementActivity:
    """Represents a citizen engagement activity."""
    activity_id: str
    name: str
    description: str
    engagement_type: EngagementType
    target_audience: List[str] = field(default_factory=list)
    communication_channels: List[CommunicationChannel] = field(default_factory=list)
    start_date: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    end_date: Optional[datetime] = None
    location: str = ""
    max_participants: Optional[int] = None
    current_participants: int = 0
    status: str = "planned"  # planned, active, completed, cancelled
    success_metrics: Dict[str, Any] = field(default_factory=dict)

@dataclass
class CitizenFeedback:
    """Represents citizen feedback for infrastructure solutions."""
    feedback_id: str
    citizen_id: str
    solution_id: str
    feedback_type: str  # suggestion, concern, support, question
    content: str
    priority: str = "medium"  # low, medium, high, critical
    status: FeedbackStatus = FeedbackStatus.RECEIVED
    submitted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    response: str = ""
    tags: List[str] = field(default_factory=list)

@dataclass
class EngagementCampaign:
    """Represents a citizen engagement campaign."""
    campaign_id: str
    name: str
    description: str
    solution_id: str
    target_audience_size: int
    activities: List[EngagementActivity] = field(default_factory=list)
    feedback_collected: List[CitizenFeedback] = field(default_factory=list)
    start_date: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    end_date: Optional[datetime] = None
    status: str = "planning"  # planning, active, completed, evaluating
    success_metrics: Dict[str, Any] = field(default_factory=dict)
    budget: float = 0.0
    actual_cost: float = 0.0

class CitizenEngagement:
    """
    Comprehensive citizen engagement management for infrastructure solutions.
    
    Features:
    - Multi-channel communication strategies
    - Feedback collection and management
    - Engagement campaign planning
    - Participation tracking and analytics
    - Stakeholder relationship management
    - Community outreach programs
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the citizen engagement manager.
        
        Args:
            config: Configuration dictionary with engagement parameters
        """
        self.config = config
        self.campaigns: List[EngagementCampaign] = []
        self.activities: List[EngagementActivity] = []
        self.feedback: List[CitizenFeedback] = []
        
        # Engagement parameters
        self.default_engagement_duration = config.get("default_engagement_duration", 30)
        self.feedback_response_time = config.get("feedback_response_time", 48)  # hours
        self.min_participation_rate = config.get("min_participation_rate", 0.1)  # 10%
        
        # Communication templates
        self.communication_templates = self._load_communication_templates()
        self.engagement_strategies = self._load_engagement_strategies()
        
        logger.info("Citizen Engagement manager initialized successfully")
    
    def create_engagement_campaign(self, solution: Solution, target_audience_size: int,
                                 start_date: Optional[datetime] = None) -> EngagementCampaign:
        """
        Create a citizen engagement campaign for a solution.
        
        Args:
            solution: Solution to engage citizens about
            target_audience_size: Estimated size of target audience
            start_date: Optional start date for the campaign
            
        Returns:
            EngagementCampaign with complete engagement plan
        """
        try:
            logger.info(f"Creating engagement campaign for solution: {solution.solution_id}")
            
            # Generate campaign ID
            campaign_id = str(uuid.uuid4())
            
            # Create engagement activities
            activities = self._create_engagement_activities(solution)
            
            # Create campaign
            campaign = EngagementCampaign(
                campaign_id=campaign_id,
                name=f"Citizen Engagement for {solution.name}",
                description=f"Engage citizens in the planning and implementation of {solution.name}",
                solution_id=solution.solution_id,
                target_audience_size=target_audience_size,
                activities=activities,
                start_date=start_date or datetime.now(timezone.utc),
                budget=solution.estimated_cost * 0.05  # 5% of solution cost for engagement
            )
            
            # Store campaign
            self.campaigns.append(campaign)
            
            logger.info(f"Engagement campaign created: {campaign_id}")
            return campaign
            
        except Exception as e:
            logger.error(f"Failed to create engagement campaign for solution {solution.solution_id}: {e}")
            raise
    
    def _create_engagement_activities(self, solution: Solution) -> List[EngagementActivity]:
        """Create engagement activities for a solution."""
        activities = []
        
        # Base activities for all solutions
        base_activities = [
            ("Information Session", EngagementType.INFORMATION, "Share information about the solution"),
            ("Public Consultation", EngagementType.CONSULTATION, "Gather public input and feedback"),
            ("Community Workshop", EngagementType.INVOLVEMENT, "Interactive workshop with stakeholders"),
            ("Feedback Collection", EngagementType.CONSULTATION, "Ongoing feedback collection"),
            ("Progress Updates", EngagementType.INFORMATION, "Regular updates on implementation")
        ]
        
        # Adjust activities based on solution type
        if solution.solution_type == SolutionType.CITIZEN_ENGAGEMENT:
            # Citizen engagement solutions need more collaborative activities
            base_activities.extend([
                ("Co-Design Session", EngagementType.COLLABORATION, "Collaborative design with citizens"),
                ("Community Decision Making", EngagementType.EMPOWERMENT, "Community-led decision making")
            ])
        elif solution.solution_type == SolutionType.GREEN_INFRASTRUCTURE:
            # Green infrastructure needs environmental awareness activities
            base_activities.extend([
                ("Environmental Education", EngagementType.INFORMATION, "Environmental impact education"),
                ("Sustainability Workshop", EngagementType.INVOLVEMENT, "Sustainability best practices")
            ])
        elif solution.solution_type == SolutionType.SMART_TECHNOLOGY:
            # Smart technology needs technology literacy activities
            base_activities.extend([
                ("Technology Demo", EngagementType.INFORMATION, "Demonstrate smart technology features"),
                ("Digital Skills Training", EngagementType.INVOLVEMENT, "Training on new technology")
            ])
        
        # Create activity objects
        for i, (name, engagement_type, description) in enumerate(base_activities):
            activity = EngagementActivity(
                activity_id=str(uuid.uuid4()),
                name=name,
                description=description,
                engagement_type=engagement_type,
                communication_channels=self._get_channels_for_activity(engagement_type),
                start_date=datetime.now(timezone.utc) + timedelta(days=i * 7),  # Stagger activities
                end_date=datetime.now(timezone.utc) + timedelta(days=i * 7 + 3),  # 3-day duration
                max_participants=self._estimate_participants(engagement_type, solution)
            )
            activities.append(activity)
        
        return activities
    
    def _get_channels_for_activity(self, engagement_type: EngagementType) -> List[CommunicationChannel]:
        """Get appropriate communication channels for an activity type."""
        if engagement_type == EngagementType.INFORMATION:
            return [CommunicationChannel.WEBSITE, CommunicationChannel.EMAIL, CommunicationChannel.NEWSLETTER]
        elif engagement_type == EngagementType.CONSULTATION:
            return [CommunicationChannel.WEBSITE, CommunicationChannel.SOCIAL_MEDIA, CommunicationChannel.EMAIL]
        elif engagement_type == EngagementType.INVOLVEMENT:
            return [CommunicationChannel.IN_PERSON, CommunicationChannel.WEBSITE, CommunicationChannel.MOBILE_APP]
        elif engagement_type == EngagementType.COLLABORATION:
            return [CommunicationChannel.IN_PERSON, CommunicationChannel.WEBSITE, CommunicationChannel.MOBILE_APP]
        else:  # EMPOWERMENT
            return [CommunicationChannel.IN_PERSON, CommunicationChannel.WEBSITE, CommunicationChannel.SOCIAL_MEDIA]
    
    def _estimate_participants(self, engagement_type: EngagementType, solution: Solution) -> int:
        """Estimate number of participants for an activity."""
        base_participants = 100
        
        if engagement_type == EngagementType.INFORMATION:
            return base_participants * 5  # Information sessions can reach more people
        elif engagement_type == EngagementType.CONSULTATION:
            return base_participants * 3  # Consultation activities
        elif engagement_type == EngagementType.INVOLVEMENT:
            return base_participants * 2  # Involvement activities
        elif engagement_type == EngagementType.COLLABORATION:
            return base_participants  # Collaboration activities
        else:  # EMPOWERMENT
            return base_participants // 2  # Empowerment activities are more intensive
    
    def collect_feedback(self, campaign_id: str, citizen_id: str, feedback_type: str,
                        content: str, priority: str = "medium") -> CitizenFeedback:
        """
        Collect feedback from citizens.
        
        Args:
            campaign_id: ID of the engagement campaign
            citizen_id: ID of the citizen providing feedback
            feedback_type: Type of feedback
            content: Feedback content
            priority: Priority level of the feedback
            
        Returns:
            CitizenFeedback object
        """
        try:
            logger.info(f"Collecting feedback from citizen {citizen_id} for campaign {campaign_id}")
            
            # Find the campaign
            campaign = self.get_campaign_by_id(campaign_id)
            if not campaign:
                raise ValueError(f"Campaign {campaign_id} not found")
            
            # Create feedback
            feedback = CitizenFeedback(
                feedback_id=str(uuid.uuid4()),
                citizen_id=citizen_id,
                solution_id=campaign.solution_id,
                feedback_type=feedback_type,
                content=content,
                priority=priority
            )
            
            # Store feedback
            self.feedback.append(feedback)
            campaign.feedback_collected.append(feedback)
            
            logger.info(f"Feedback collected: {feedback.feedback_id}")
            return feedback
            
        except Exception as e:
            logger.error(f"Failed to collect feedback: {e}")
            raise
    
    def acknowledge_feedback(self, feedback_id: str, response: str) -> bool:
        """
        Acknowledge and respond to citizen feedback.
        
        Args:
            feedback_id: ID of the feedback to acknowledge
            response: Response message to the citizen
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Find the feedback
            feedback = self.get_feedback_by_id(feedback_id)
            if not feedback:
                logger.warning(f"Feedback {feedback_id} not found")
                return False
            
            # Update feedback
            feedback.status = FeedbackStatus.ACKNOWLEDGED
            feedback.acknowledged_at = datetime.now(timezone.utc)
            feedback.response = response
            
            logger.info(f"Feedback {feedback_id} acknowledged")
            return True
            
        except Exception as e:
            logger.error(f"Failed to acknowledge feedback {feedback_id}: {e}")
            return False
    
    def resolve_feedback(self, feedback_id: str, resolution_notes: str) -> bool:
        """
        Mark feedback as resolved.
        
        Args:
            feedback_id: ID of the feedback to resolve
            resolution_notes: Notes about the resolution
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Find the feedback
            feedback = self.get_feedback_by_id(feedback_id)
            if not feedback:
                logger.warning(f"Feedback {feedback_id} not found")
                return False
            
            # Update feedback
            feedback.status = FeedbackStatus.RESOLVED
            feedback.resolved_at = datetime.now(timezone.utc)
            feedback.response += f"\n\nResolution: {resolution_notes}"
            
            logger.info(f"Feedback {feedback_id} resolved")
            return True
            
        except Exception as e:
            logger.error(f"Failed to resolve feedback {feedback_id}: {e}")
            return False
    
    def get_campaign_by_id(self, campaign_id: str) -> Optional[EngagementCampaign]:
        """Get engagement campaign by ID."""
        for campaign in self.campaigns:
            if campaign.campaign_id == campaign_id:
                return campaign
        return None
    
    def get_feedback_by_id(self, feedback_id: str) -> Optional[CitizenFeedback]:
        """Get feedback by ID."""
        for feedback in self.feedback:
            if feedback.feedback_id == feedback_id:
                return feedback
        return None
    
    def get_campaigns_for_solution(self, solution_id: str) -> List[EngagementCampaign]:
        """Get all engagement campaigns for a solution."""
        return [campaign for campaign in self.campaigns if campaign.solution_id == solution_id]
    
    def get_feedback_for_campaign(self, campaign_id: str) -> List[CitizenFeedback]:
        """Get all feedback for a campaign."""
        return [feedback for feedback in self.feedback if feedback.campaign_id == campaign_id]
    
    def calculate_engagement_metrics(self, campaign_id: str) -> Dict[str, Any]:
        """Calculate engagement metrics for a campaign."""
        try:
            campaign = self.get_campaign_by_id(campaign_id)
            if not campaign:
                return {}
            
            # Calculate participation rate
            total_participants = sum(activity.current_participants for activity in campaign.activities)
            participation_rate = total_participants / campaign.target_audience_size if campaign.target_audience_size > 0 else 0
            
            # Calculate feedback metrics
            feedback_count = len(campaign.feedback_collected)
            feedback_by_status = {}
            for status in FeedbackStatus:
                feedback_by_status[status.value] = len([f for f in campaign.feedback_collected if f.status == status])
            
            # Calculate response time
            response_times = []
            for feedback in campaign.feedback_collected:
                if feedback.acknowledged_at and feedback.submitted_at:
                    response_time = (feedback.acknowledged_at - feedback.submitted_at).total_seconds() / 3600  # hours
                    response_times.append(response_time)
            
            avg_response_time = sum(response_times) / len(response_times) if response_times else 0
            
            return {
                "participation_rate": participation_rate,
                "total_participants": total_participants,
                "feedback_count": feedback_count,
                "feedback_by_status": feedback_by_status,
                "average_response_time_hours": avg_response_time,
                "success_score": self._calculate_success_score(campaign, participation_rate, feedback_count)
            }
            
        except Exception as e:
            logger.error(f"Failed to calculate engagement metrics for campaign {campaign_id}: {e}")
            return {}
    
    def _calculate_success_score(self, campaign: EngagementCampaign, participation_rate: float, feedback_count: int) -> float:
        """Calculate overall success score for a campaign."""
        # Base score from participation
        participation_score = min(participation_rate / self.min_participation_rate, 1.0)
        
        # Feedback score (normalized)
        feedback_score = min(feedback_count / 100, 1.0)  # Assume 100 feedback items is excellent
        
        # Budget efficiency score
        budget_efficiency = 1.0 - (campaign.actual_cost / campaign.budget) if campaign.budget > 0 else 1.0
        
        # Weighted average
        success_score = (
            participation_score * 0.4 +
            feedback_score * 0.3 +
            budget_efficiency * 0.3
        )
        
        return min(success_score, 1.0)
    
    def _load_communication_templates(self) -> Dict[str, Any]:
        """Load communication templates for different engagement types."""
        return {
            "information": {
                "subject": "Important Information About {solution_name}",
                "body": "We would like to share important information about {solution_name}...",
                "call_to_action": "Learn more on our website"
            },
            "consultation": {
                "subject": "Your Input Needed: {solution_name}",
                "body": "We value your opinion and would like to hear your thoughts about {solution_name}...",
                "call_to_action": "Share your feedback"
            },
            "involvement": {
                "subject": "Join Us: {solution_name} Workshop",
                "body": "We invite you to participate in a workshop about {solution_name}...",
                "call_to_action": "Register for the workshop"
            }
        }
    
    def _load_engagement_strategies(self) -> Dict[str, Any]:
        """Load engagement strategies for different solution types."""
        return {
            "road_repair": {
                "focus": "Safety and convenience",
                "channels": ["website", "social_media", "local_news"],
                "duration": 30
            },
            "smart_technology": {
                "focus": "Innovation and efficiency",
                "channels": ["website", "mobile_app", "demonstrations"],
                "duration": 60
            },
            "green_infrastructure": {
                "focus": "Environmental benefits",
                "channels": ["website", "community_events", "educational_materials"],
                "duration": 90
            }
        }
    
    def export_campaign_report(self, campaign_id: str, format: str = "json") -> str:
        """Export campaign report to specified format."""
        try:
            campaign = self.get_campaign_by_id(campaign_id)
            if not campaign:
                raise ValueError(f"Campaign {campaign_id} not found")
            
            if format.lower() == "json":
                # Prepare report data
                report_data = {
                    "campaign": campaign.__dict__,
                    "metrics": self.calculate_engagement_metrics(campaign_id),
                    "exported_at": datetime.now(timezone.utc).isoformat()
                }
                return json.dumps(report_data, default=str, indent=2)
            else:
                raise ValueError(f"Unsupported format: {format}")
                
        except Exception as e:
            logger.error(f"Failed to export campaign report: {e}")
            raise
    
    def cleanup(self):
        """Clean up resources."""
        try:
            # Clear data
            self.campaigns.clear()
            self.activities.clear()
            self.feedback.clear()
            logger.info("Citizen Engagement cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
