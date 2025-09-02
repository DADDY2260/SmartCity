"""
Database Repositories for CNM Project
Enterprise-grade data access layer with caching, validation, and monitoring
"""

from typing import List, Optional, Dict, Any, Union
from datetime import datetime, timezone
import asyncio
import logging
from sqlalchemy.orm import Session, Query
from sqlalchemy import and_, or_, desc, asc, func
from sqlalchemy.exc import SQLAlchemyError
import redis
import pickle
import json
from dataclasses import dataclass
from enum import Enum

from .models import (
    Base, InfrastructureIssue, SocialMediaPost, SensorData, 
    SatelliteData, GovernmentData, AnalysisResult
)
from .database_manager import DatabaseManager

logger = logging.getLogger(__name__)

class RepositoryError(Exception):
    """Base exception for repository operations."""
    pass

class DataNotFoundError(RepositoryError):
    """Raised when requested data is not found."""
    pass

class ValidationError(RepositoryError):
    """Raised when data validation fails."""
    pass

class CacheError(RepositoryError):
    """Raised when caching operations fail."""
    pass

@dataclass
class QueryOptions:
    """Query options for repository operations."""
    limit: Optional[int] = None
    offset: Optional[int] = None
    order_by: Optional[str] = None
    order_direction: str = "desc"
    include_deleted: bool = False
    use_cache: bool = True
    cache_ttl: int = 3600

@dataclass
class FilterCriteria:
    """Filter criteria for repository queries."""
    field: str
    operator: str  # eq, ne, gt, lt, gte, lte, like, in, between
    value: Any
    logical_operator: str = "and"  # and, or

class BaseRepository:
    """Base repository with common functionality."""
    
    def __init__(self, db_manager: DatabaseManager, cache_ttl: int = 3600):
        self.db_manager = db_manager
        self.cache_ttl = cache_ttl
        self.redis_client = None
        self._setup_caching()
    
    def _setup_caching(self):
        """Setup Redis caching if available."""
        try:
            if hasattr(self.db_manager, 'redis_client') and self.db_manager.redis_client:
                self.redis_client = self.db_manager.redis_client
                logger.info("Redis caching enabled for repository")
            else:
                logger.info("Redis caching disabled for repository")
        except Exception as e:
            logger.warning(f"Failed to setup Redis caching: {e}")
    
    def _get_cache_key(self, operation: str, **kwargs) -> str:
        """Generate cache key for operation."""
        key_parts = [self.__class__.__name__, operation]
        for k, v in sorted(kwargs.items()):
            if v is not None:
                key_parts.append(f"{k}:{v}")
        return ":".join(key_parts)
    
    def _get_from_cache(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        try:
            if self.redis_client:
                cached_data = self.redis_client.get(key)
                if cached_data:
                    return pickle.loads(cached_data)
        except Exception as e:
            logger.warning(f"Cache retrieval failed: {e}")
        return None
    
    def _set_cache(self, key: str, value: Any, ttl: int = None):
        """Set value in cache."""
        try:
            if self.redis_client:
                ttl = ttl or self.cache_ttl
                serialized_value = pickle.dumps(value)
                self.redis_client.setex(key, ttl, serialized_value)
        except Exception as e:
            logger.warning(f"Cache setting failed: {e}")
    
    def _invalidate_cache(self, pattern: str):
        """Invalidate cache entries matching pattern."""
        try:
            if self.redis_client:
                keys = self.redis_client.keys(pattern)
                if keys:
                    self.redis_client.delete(*keys)
        except Exception as e:
            logger.warning(f"Cache invalidation failed: {e}")
    
    def _build_query(self, session: Session, model_class, filters: List[FilterCriteria] = None) -> Query:
        """Build SQLAlchemy query with filters."""
        query = session.query(model_class)
        
        if filters:
            conditions = []
            for filter_crit in filters:
                condition = self._build_filter_condition(model_class, filter_crit)
                if condition is not None:
                    conditions.append(condition)
            
            if conditions:
                if len(conditions) == 1:
                    query = query.filter(conditions[0])
                else:
                    # Group conditions by logical operator
                    and_conditions = [c for c in conditions if c.logical_operator == "and"]
                    or_conditions = [c for c in conditions if c.logical_operator == "or"]
                    
                    if and_conditions and or_conditions:
                        query = query.filter(and_(*and_conditions), or_(*or_conditions))
                    elif and_conditions:
                        query = query.filter(and_(*and_conditions))
                    elif or_conditions:
                        query = query.filter(or_(*or_conditions))
        
        return query
    
    def _build_filter_condition(self, model_class, filter_crit: FilterCriteria):
        """Build individual filter condition."""
        if not hasattr(model_class, filter_crit.field):
            logger.warning(f"Field {filter_crit.field} not found in {model_class.__name__}")
            return None
        
        field = getattr(model_class, filter_crit.field)
        
        if filter_crit.operator == "eq":
            return field == filter_crit.value
        elif filter_crit.operator == "ne":
            return field != filter_crit.value
        elif filter_crit.operator == "gt":
            return field > filter_crit.value
        elif filter_crit.operator == "lt":
            return field < filter_crit.value
        elif filter_crit.operator == "gte":
            return field >= filter_crit.value
        elif filter_crit.operator == "lte":
            return field <= filter_crit.value
        elif filter_crit.operator == "like":
            return field.like(f"%{filter_crit.value}%")
        elif filter_crit.operator == "in":
            return field.in_(filter_crit.value)
        elif filter_crit.operator == "between":
            if isinstance(filter_crit.value, (list, tuple)) and len(filter_crit.value) == 2:
                return field.between(filter_crit.value[0], filter_crit.value[1])
        
        logger.warning(f"Unsupported operator: {filter_crit.operator}")
        return None
    
    def _apply_query_options(self, query: Query, options: QueryOptions) -> Query:
        """Apply query options (limit, offset, ordering)."""
        if options.order_by and hasattr(query.column_descriptions[0]['type'], options.order_by):
            order_field = getattr(query.column_descriptions[0]['type'], options.order_by)
            if options.order_direction.lower() == "desc":
                query = query.order_by(desc(order_field))
            else:
                query = query.order_by(asc(order_field))
        
        if options.offset:
            query = query.offset(options.offset)
        
        if options.limit:
            query = query.limit(options.limit)
        
        return query

class InfrastructureRepository(BaseRepository):
    """Repository for infrastructure issues."""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager)
    
    async def create_issue(self, issue_data: Dict[str, Any]) -> InfrastructureIssue:
        """Create a new infrastructure issue."""
        try:
            with self.db_manager.get_session() as session:
                issue = InfrastructureIssue(**issue_data)
                session.add(issue)
                session.commit()
                session.refresh(issue)
                
                # Invalidate cache
                self._invalidate_cache(f"{self.__class__.__name__}:*")
                
                logger.info(f"Created infrastructure issue: {issue.id}")
                return issue
                
        except Exception as e:
            logger.error(f"Failed to create infrastructure issue: {e}")
            raise RepositoryError(f"Failed to create issue: {e}")
    
    async def get_issue_by_id(self, issue_id: int, use_cache: bool = True) -> Optional[InfrastructureIssue]:
        """Get infrastructure issue by ID."""
        cache_key = self._get_cache_key("get_by_id", issue_id=issue_id)
        
        if use_cache:
            cached_issue = self._get_from_cache(cache_key)
            if cached_issue:
                return cached_issue
        
        try:
            with self.db_manager.get_session() as session:
                issue = session.query(InfrastructureIssue).filter(
                    InfrastructureIssue.id == issue_id
                ).first()
                
                if issue and use_cache:
                    self._set_cache(cache_key, issue)
                
                return issue
                
        except Exception as e:
            logger.error(f"Failed to get issue {issue_id}: {e}")
            raise RepositoryError(f"Failed to get issue: {e}")
    
    async def get_issues_by_location(self, latitude: float, longitude: float, radius_km: float = 5.0, 
                                   options: QueryOptions = None) -> List[InfrastructureIssue]:
        """Get issues within a geographic radius."""
        options = options or QueryOptions()
        cache_key = self._get_cache_key("get_by_location", lat=latitude, lng=longitude, radius=radius_km)
        
        if options.use_cache:
            cached_issues = self._get_from_cache(cache_key)
            if cached_issues:
                return cached_issues
        
        try:
            with self.db_manager.get_session() as session:
                # Simple distance calculation (can be enhanced with PostGIS)
                issues = session.query(InfrastructureIssue).filter(
                    and_(
                        InfrastructureIssue.latitude.isnot(None),
                        InfrastructureIssue.longitude.isnot(None)
                    )
                ).all()
                
                # Filter by distance
                nearby_issues = []
                for issue in issues:
                    distance = self._calculate_distance(
                        latitude, longitude, 
                        issue.latitude, issue.longitude
                    )
                    if distance <= radius_km:
                        nearby_issues.append(issue)
                
                # Apply query options
                if options.limit:
                    nearby_issues = nearby_issues[:options.limit]
                
                if options.use_cache:
                    self._set_cache(cache_key, nearby_issues)
                
                return nearby_issues
                
        except Exception as e:
            logger.error(f"Failed to get issues by location: {e}")
            raise RepositoryError(f"Failed to get issues by location: {e}")
    
    async def update_issue(self, issue_id: int, update_data: Dict[str, Any]) -> Optional[InfrastructureIssue]:
        """Update an infrastructure issue."""
        try:
            with self.db_manager.get_session() as session:
                issue = session.query(InfrastructureIssue).filter(
                    InfrastructureIssue.id == issue_id
                ).first()
                
                if not issue:
                    raise DataNotFoundError(f"Issue {issue_id} not found")
                
                # Update fields
                for field, value in update_data.items():
                    if hasattr(issue, field):
                        setattr(issue, field, value)
                
                issue.updated_at = datetime.now(timezone.utc)
                session.commit()
                session.refresh(issue)
                
                # Invalidate cache
                self._invalidate_cache(f"{self.__class__.__name__}:*")
                
                logger.info(f"Updated infrastructure issue: {issue_id}")
                return issue
                
        except Exception as e:
            logger.error(f"Failed to update issue {issue_id}: {e}")
            raise RepositoryError(f"Failed to update issue: {e}")
    
    async def delete_issue(self, issue_id: int) -> bool:
        """Delete an infrastructure issue."""
        try:
            with self.db_manager.get_session() as session:
                issue = session.query(InfrastructureIssue).filter(
                    InfrastructureIssue.id == issue_id
                ).first()
                
                if not issue:
                    raise DataNotFoundError(f"Issue {issue_id} not found")
                
                session.delete(issue)
                session.commit()
                
                # Invalidate cache
                self._invalidate_cache(f"{self.__class__.__name__}:*")
                
                logger.info(f"Deleted infrastructure issue: {issue_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to delete issue {issue_id}: {e}")
            raise RepositoryError(f"Failed to delete issue: {e}")
    
    async def search_issues(self, search_term: str, filters: List[FilterCriteria] = None,
                          options: QueryOptions = None) -> List[InfrastructureIssue]:
        """Search infrastructure issues."""
        options = options or QueryOptions()
        cache_key = self._get_cache_key("search", term=search_term, filters=str(filters))
        
        if options.use_cache:
            cached_results = self._get_from_cache(cache_key)
            if cached_results:
                return cached_results
        
        try:
            with self.db_manager.get_session() as session:
                query = session.query(InfrastructureIssue).filter(
                    or_(
                        InfrastructureIssue.title.ilike(f"%{search_term}%"),
                        InfrastructureIssue.description.ilike(f"%{search_term}%"),
                        InfrastructureIssue.address.ilike(f"%{search_term}%")
                    )
                )
                
                # Apply additional filters
                if filters:
                    for filter_crit in filters:
                        condition = self._build_filter_condition(InfrastructureIssue, filter_crit)
                        if condition:
                            query = query.filter(condition)
                
                # Apply query options
                query = self._apply_query_options(query, options)
                
                results = query.all()
                
                if options.use_cache:
                    self._set_cache(cache_key, results)
                
                return results
                
        except Exception as e:
            logger.error(f"Failed to search issues: {e}")
            raise RepositoryError(f"Failed to search issues: {e}")
    
    def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in kilometers."""
        from math import radians, cos, sin, asin, sqrt
        
        # Convert to radians
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        
        # Earth's radius in kilometers
        r = 6371
        
        return c * r

class SocialMediaRepository(BaseRepository):
    """Repository for social media posts."""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager)
    
    async def create_post(self, post_data: Dict[str, Any]) -> SocialMediaPost:
        """Create a new social media post."""
        try:
            with self.db_manager.get_session() as session:
                post = SocialMediaPost(**post_data)
                session.add(post)
                session.commit()
                session.refresh(post)
                
                # Invalidate cache
                self._invalidate_cache(f"{self.__class__.__name__}:*")
                
                logger.info(f"Created social media post: {post.id}")
                return post
                
        except Exception as e:
            logger.error(f"Failed to create social media post: {e}")
            raise RepositoryError(f"Failed to create post: {e}")
    
    async def get_posts_by_platform(self, platform: str, options: QueryOptions = None) -> List[SocialMediaPost]:
        """Get posts by platform."""
        options = options or QueryOptions()
        cache_key = self._get_cache_key("get_by_platform", platform=platform)
        
        if options.use_cache:
            cached_posts = self._get_from_cache(cache_key)
            if cached_posts:
                return cached_posts
        
        try:
            with self.db_manager.get_session() as session:
                query = session.query(SocialMediaPost).filter(
                    SocialMediaPost.platform == platform
                )
                
                # Apply query options
                query = self._apply_query_options(query, options)
                
                posts = query.all()
                
                if options.use_cache:
                    self._set_cache(cache_key, posts)
                
                return posts
                
        except Exception as e:
            logger.error(f"Failed to get posts by platform {platform}: {e}")
            raise RepositoryError(f"Failed to get posts by platform: {e}")
    
    async def get_posts_by_sentiment(self, sentiment_label: str, options: QueryOptions = None) -> List[SocialMediaPost]:
        """Get posts by sentiment."""
        options = options or QueryOptions()
        cache_key = self._get_cache_key("get_by_sentiment", sentiment=sentiment_label)
        
        if options.use_cache:
            cached_posts = self._get_from_cache(cache_key)
            if cached_posts:
                return cached_posts
        
        try:
            with self.db_manager.get_session() as session:
                query = session.query(SocialMediaPost).filter(
                    SocialMediaPost.sentiment_label == sentiment_label
                )
                
                # Apply query options
                query = self._apply_query_options(query, options)
                
                posts = query.all()
                
                if options.use_cache:
                    self._set_cache(cache_key, posts)
                
                return posts
                
        except Exception as e:
            logger.error(f"Failed to get posts by sentiment {sentiment_label}: {e}")
            raise RepositoryError(f"Failed to get posts by sentiment: {e}")

class SensorRepository(BaseRepository):
    """Repository for sensor data."""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager)
    
    async def create_sensor_data(self, sensor_data: Dict[str, Any]) -> SensorData:
        """Create new sensor data."""
        try:
            with self.db_manager.get_session() as session:
                data = SensorData(**sensor_data)
                session.add(data)
                session.commit()
                session.refresh(data)
                
                # Invalidate cache
                self._invalidate_cache(f"{self.__class__.__name__}:*")
                
                logger.info(f"Created sensor data: {data.id}")
                return data
                
        except Exception as e:
            logger.error(f"Failed to create sensor data: {e}")
            raise RepositoryError(f"Failed to create sensor data: {e}")
    
    async def get_sensor_data_by_type(self, sensor_type: str, options: QueryOptions = None) -> List[SensorData]:
        """Get sensor data by type."""
        options = options or QueryOptions()
        cache_key = self._get_cache_key("get_by_type", sensor_type=sensor_type)
        
        if options.use_cache:
            cached_data = self._get_from_cache(cache_key)
            if cached_data:
                return cached_data
        
        try:
            with self.db_manager.get_session() as session:
                query = session.query(SensorData).filter(
                    SensorData.sensor_type == sensor_type
                )
                
                # Apply query options
                query = self._apply_query_options(query, options)
                
                data = query.all()
                
                if options.use_cache:
                    self._set_cache(cache_key, data)
                
                return data
                
        except Exception as e:
            logger.error(f"Failed to get sensor data by type {sensor_type}: {e}")
            raise RepositoryError(f"Failed to get sensor data by type: {e}")
    
    async def get_sensor_data_by_location(self, latitude: float, longitude: float, radius_km: float = 1.0,
                                        options: QueryOptions = None) -> List[SensorData]:
        """Get sensor data within geographic radius."""
        options = options or QueryOptions()
        cache_key = self._get_cache_key("get_by_location", lat=latitude, lng=longitude, radius=radius_km)
        
        if options.use_cache:
            cached_data = self._get_from_cache(cache_key)
            if cached_data:
                return cached_data
        
        try:
            with self.db_manager.get_session() as session:
                # Get sensor data with location
                data = session.query(SensorData).filter(
                    and_(
                        SensorData.latitude.isnot(None),
                        SensorData.longitude.isnot(None)
                    )
                ).all()
                
                # Filter by distance
                nearby_data = []
                for item in data:
                    distance = self._calculate_distance(
                        latitude, longitude,
                        item.latitude, item.longitude
                    )
                    if distance <= radius_km:
                        nearby_data.append(item)
                
                # Apply query options
                if options.limit:
                    nearby_data = nearby_data[:options.limit]
                
                if options.use_cache:
                    self._set_cache(cache_key, nearby_data)
                
                return nearby_data
                
        except Exception as e:
            logger.error(f"Failed to get sensor data by location: {e}")
            raise RepositoryError(f"Failed to get sensor data by location: {e}")
    
    def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in kilometers."""
        from math import radians, cos, sin, asin, sqrt
        
        # Convert to radians
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        
        # Earth's radius in kilometers
        r = 6371
        
        return c * r
