"""
Search endpoints for messages.
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from .. import schemas

router = APIRouter()

@router.get("/messages", response_model=schemas.APIResponse)
async def search_messages(
    query: str = Query(..., min_length=1, max_length=100, description="Search keyword"),
    limit: int = Query(20, ge=1, le=100, description="Maximum results to return"),
    channel: str = Query(None, description="Filter by channel name"),
    db: Session = Depends(get_db)
):
    """
    Search for messages containing specific keywords.
    
    Returns messages matching the search query with relevance scoring.
    """
    try:
        sql_query = """
        SELECT 
            fm.message_id,
            dc.channel_name,
            fm.message_text,
            dd.full_date as message_date,
            fm.view_count,
            fm.forward_count,
            fm.has_image,
            -- Simple relevance score based on keyword frequency
            (
                LENGTH(fm.message_text) - LENGTH(REPLACE(LOWER(fm.message_text), LOWER(:query), ''))
            ) / LENGTH(:query) as relevance_score
        FROM marts.fct_messages fm
        JOIN marts.dim_channels dc ON fm.channel_key = dc.channel_key
        JOIN marts.dim_dates dd ON fm.date_key = dd.date_key
        WHERE LOWER(fm.message_text) LIKE '%' || LOWER(:query) || '%'
        """
        
        params = {"query": query, "limit": limit}
        
        if channel:
            sql_query += " AND dc.channel_name = :channel"
            params["channel"] = channel
            
        sql_query += """
        ORDER BY relevance_score DESC, fm.view_count DESC
        LIMIT :limit;
        """
        
        result = db.execute(sql_query, params).fetchall()
        
        return {
            "success": True,
            "message": f"Found {len(result)} messages matching '{query}'",
            "data": {
                "query": query,
                "results": [
                    {
                        "message_id": row[0],
                        "channel_name": row[1],
                        "message_text": row[2],
                        "message_date": row[3].isoformat(),
                        "view_count": row[4],
                        "forward_count": row[5],
                        "has_image": row[6],
                        "relevance_score": float(row[7]) if row[7] else 0.0
                    }
                    for row in result
                ]
            },
            "count": len(result)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching messages: {str(e)}")