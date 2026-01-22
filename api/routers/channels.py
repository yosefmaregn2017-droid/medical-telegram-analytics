"""
Channel-specific endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from .. import schemas

router = APIRouter()

@router.get("/{channel_name}/activity", response_model=schemas.APIResponse)
async def get_channel_activity(
    channel_name: str = Path(..., description="Name of the Telegram channel"),
    days: int = 7,
    db: Session = Depends(get_db)
):
    """
    Get posting activity and trends for a specific channel.
    
    Returns daily activity metrics for the specified number of days.
    """
    try:
        # Validate channel exists
        channel_check = db.execute(
            "SELECT 1 FROM marts.dim_channels WHERE channel_name = :channel_name",
            {"channel_name": channel_name}
        ).fetchone()
        
        if not channel_check:
            raise HTTPException(status_code=404, detail=f"Channel '{channel_name}' not found")
        
        query = """
        SELECT 
            dd.full_date as date,
            COUNT(fm.message_id) as post_count,
            COALESCE(AVG(fm.view_count), 0) as avg_views,
            COALESCE(AVG(fm.forward_count), 0) as avg_forwards
        FROM marts.dim_dates dd
        LEFT JOIN marts.fct_messages fm ON dd.date_key = fm.date_key
        LEFT JOIN marts.dim_channels dc ON fm.channel_key = dc.channel_key
        WHERE dc.channel_name = :channel_name
          AND dd.full_date >= CURRENT_DATE - INTERVAL ':days days'
        GROUP BY dd.full_date
        ORDER BY dd.full_date DESC;
        """
        
        result = db.execute(query, {"channel_name": channel_name, "days": days}).fetchall()
        
        return {
            "success": True,
            "message": f"Activity for channel '{channel_name}'",
            "data": {
                "channel_name": channel_name,
                "activity": [
                    {
                        "date": row[0].strftime("%Y-%m-%d"),
                        "post_count": row[1],
                        "avg_views": float(row[2]),
                        "avg_forwards": float(row[3])
                    }
                    for row in result
                ]
            },
            "count": len(result)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching channel activity: {str(e)}")

@router.get("/", response_model=schemas.APIResponse)
async def list_channels(db: Session = Depends(get_db)):
    """
    List all available channels with basic stats.
    """
    try:
        query = """
        SELECT 
            channel_name,
            channel_type,
            total_posts,
            avg_views,
            total_images
        FROM marts.dim_channels
        ORDER BY total_posts DESC;
        """
        
        result = db.execute(query).fetchall()
        
        return {
            "success": True,
            "message": f"Found {len(result)} channels",
            "data": {
                "channels": [
                    {
                        "channel_name": row[0],
                        "channel_type": row[1],
                        "total_posts": row[2],
                        "avg_views": float(row[3]),
                        "total_images": row[4]
                    }
                    for row in result
                ]
            },
            "count": len(result)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing channels: {str(e)}")