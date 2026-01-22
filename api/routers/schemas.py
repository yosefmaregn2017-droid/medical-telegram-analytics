"""
Pydantic models for request/response validation.
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

# Base schemas
class MessageBase(BaseModel):
    message_id: int
    channel_name: str
    message_text: str
    message_date: datetime
    view_count: int
    forward_count: int
    has_image: bool

class ChannelBase(BaseModel):
    channel_name: str
    channel_type: str
    total_posts: int
    avg_views: float
    total_images: int

# Request schemas
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=100, description="Search keyword")
    limit: Optional[int] = Field(10, ge=1, le=100, description="Maximum results to return")

# Response schemas
class TopProduct(BaseModel):
    product_term: str
    mention_count: int
    channels: List[str]

class ChannelActivity(BaseModel):
    date: str
    post_count: int
    avg_views: float
    avg_forwards: float

class VisualContentStats(BaseModel):
    channel_name: str
    total_images: int
    promotional_count: int
    product_display_count: int
    lifestyle_count: int
    other_count: int
    image_percentage: float

class SearchResult(MessageBase):
    pass

class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None
    count: Optional[int] = None

# Error schemas
class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[str] = None