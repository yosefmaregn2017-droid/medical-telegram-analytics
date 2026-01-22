"""
Visual content analysis endpoints.
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from .. import schemas

router = APIRouter()

@router.get("/categories", response_model=schemas.APIResponse)
async def get_image_categories(
    channel: str = Query(None, description="Filter by channel name"),
    db: Session = Depends(get_db)
):
    """
    Get breakdown of image categories across channels.
    """
    try:
        sql_query = """
        SELECT 
            dc.channel_name,
            fid.image_category,
            COUNT(*) as count,
            AVG(fid.confidence_avg) as avg_confidence
        FROM marts.fct_image_detections fid
        JOIN marts.dim_channels dc ON fid.channel_key = dc.channel_key
        WHERE fid.image_category IS NOT NULL
        """
        
        params = {}
        
        if channel:
            sql_query += " AND dc.channel_name = :channel"
            params["channel"] = channel
            
        sql_query += """
        GROUP BY dc.channel_name, fid.image_category
        ORDER BY dc.channel_name, count DESC;
        """
        
        result = db.execute(sql_query, params).fetchall()
        
        return {
            "success": True,
            "message": f"Image categories for {len(set(r[0] for r in result))} channels",
            "data": {
                "categories": [
                    {
                        "channel_name": row[0],
                        "image_category": row[1],
                        "count": row[2],
                        "avg_confidence": float(row[3]) if row[3] else 0.0
                    }
                    for row in result
                ]
            },
            "count": len(result)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching image categories: {str(e)}")

@router.get("/detected-objects", response_model=schemas.APIResponse)
async def get_detected_objects(
    limit: int = Query(10, ge=1, le=50, description="Number of top objects to return"),
    db: Session = Depends(get_db)
):
    """
    Get most frequently detected objects in images.
    """
    try:
        # Process in Python due to PostgreSQL string_split limitations
        query = "SELECT detected_classes FROM enrichment.yolo_detections WHERE detected_classes != ''"
        result = db.execute(query).fetchall()
        
        from collections import Counter
        all_objects = []
        for row in result:
            if row[0]:
                objects = row[0].split('|')
                all_objects.extend([obj.strip() for obj in objects if obj.strip()])
        
        object_counts = Counter(all_objects)
        top_objects = object_counts.most_common(limit)
        
        return {
            "success": True,
            "message": f"Top {len(top_objects)} detected objects",
            "data": {
                "objects": [
                    {
                        "object_name": obj,
                        "detection_count": count
                    }
                    for obj, count in top_objects
                ]
            },
            "count": len(top_objects)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching detected objects: {str(e)}")