"""
Reports endpoints for analytics.
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from ..database import get_db
from .. import schemas

router = APIRouter()

@router.get("/top-products", response_model=schemas.APIResponse)
async def get_top_products(
    limit: int = Query(10, ge=1, le=50, description="Number of top products to return"),
    db: Session = Depends(get_db)
):
    """
    Get the most frequently mentioned products/terms across all channels.
    
    Analyzes message text to extract product mentions.
    """
    try:
        # Simple keyword extraction - in production would use NLP
        query = """
        WITH word_counts AS (
            SELECT 
                UNNEST(REGEXP_SPLIT_TO_ARRAY(LOWER(message_text), '\s+')) as word,
                channel_name
            FROM marts.fct_messages
            WHERE message_text != ''
        ),
        filtered_words AS (
            SELECT 
                word,
                channel_name,
                COUNT(*) as mention_count
            FROM word_counts
            WHERE word NOT IN (
                'the', 'and', 'for', 'with', 'this', 'that', 'have', 'from', 
                'are', 'you', 'your', 'not', 'but', 'was', 'they', 'their',
                'has', 'had', 'will', 'can', 'should', 'would', 'could',
                'when', 'where', 'what', 'which', 'who', 'how', 'why',
                'about', 'after', 'before', 'during', 'since', 'until',
                'very', 'just', 'also', 'then', 'than', 'like', 'more',
                'most', 'some', 'any', 'all', 'every', 'each', 'both',
                'either', 'neither', 'only', 'even', 'still', 'again',
                'already', 'always', 'never', 'often', 'sometimes',
                'usually', 'maybe', 'perhaps', 'probably', 'actually',
                'really', 'especially', 'particularly', 'generally',
                'basically', 'essentially', 'specifically', 'typically',
                'normally', 'usually', 'commonly', 'frequently', 'rarely',
                'seldom', 'hardly', 'scarcely', 'barely', 'nearly',
                'almost', 'quite', 'rather', 'fairly', 'pretty', 'too',
                'enough', 'so', 'such', 'as', 'if', 'because', 'although',
                'though', 'while', 'whereas', 'unless', 'until', 'once',
                'twice', 'thrice', 'first', 'second', 'third', 'last',
                'next', 'previous', 'current', 'former', 'latter', 'other',
                'another', 'same', 'different', 'similar', 'different',
                'various', 'several', 'many', 'few', 'little', 'much',
                'more', 'less', 'least', 'most', 'best', 'worst', 'better',
                'worse', 'good', 'bad', 'great', 'small', 'large', 'big',
                'huge', 'tiny', 'short', 'long', 'high', 'low', 'new',
                'old', 'young', 'early', 'late', 'fast', 'slow', 'hot',
                'cold', 'warm', 'cool', 'dry', 'wet', 'clean', 'dirty',
                'full', 'empty', 'heavy', 'light', 'strong', 'weak',
                'hard', 'soft', 'smooth', 'rough', 'sharp', 'blunt',
                'sweet', 'sour', 'bitter', 'salty', 'spicy', 'mild',
                'fresh', 'stale', 'raw', 'cooked', 'ripe', 'unripe',
                'healthy', 'unhealthy', 'safe', 'dangerous', 'easy',
                'difficult', 'simple', 'complex', 'clear', 'vague',
                'exact', 'approximate', 'accurate', 'inaccurate',
                'correct', 'incorrect', 'true', 'false', 'real', 'fake',
                'genuine', 'fake', 'original', 'copy', 'main', 'minor',
                'major', 'minor', 'primary', 'secondary', 'key', 'crucial',
                'important', 'unimportant', 'necessary', 'unnecessary',
                'essential', 'nonessential', 'vital', 'trivial',
                'significant', 'insignificant', 'relevant', 'irrelevant',
                'useful', 'useless', 'effective', 'ineffective',
                'efficient', 'inefficient', 'productive', 'unproductive',
                'successful', 'unsuccessful', 'profitable', 'unprofitable',
                'valuable', 'worthless', 'expensive', 'cheap', 'costly',
                'affordable', 'reasonable', 'unreasonable', 'fair',
                'unfair', 'just', 'unjust', 'right', 'wrong', 'legal',
                'illegal', 'moral', 'immoral', 'ethical', 'unethical',
                'proper', 'improper', 'appropriate', 'inappropriate',
                'suitable', 'unsuitable', 'acceptable', 'unacceptable',
                'adequate', 'inadequate', 'sufficient', 'insufficient',
                'complete', 'incomplete', 'partial', 'total', 'whole',
                'entire', 'full', 'empty', 'open', 'closed', 'free',
                'busy', 'available', 'unavailable', 'present', 'absent',
                'here', 'there', 'everywhere', 'nowhere', 'somewhere',
                'anywhere', 'inside', 'outside', 'above', 'below',
                'over', 'under', 'beneath', 'beside', 'between',
                'among', 'around', 'through', 'across', 'along',
                'toward', 'away', 'back', 'forward', 'up', 'down',
                'left', 'right', 'north', 'south', 'east', 'west',
                'top', 'bottom', 'front', 'back', 'center', 'middle',
                'edge', 'corner', 'side', 'end', 'start', 'beginning',
                'today', 'yesterday', 'tomorrow', 'now', 'then',
                'soon', 'later', 'early', 'late', 'always', 'never',
                'often', 'sometimes', 'usually', 'rarely', 'seldom',
                'frequently', 'infrequently', 'regularly', 'irregularly',
                'constantly', 'occasionally', 'periodically', 'sporadically',
                'continuously', 'intermittently', 'consistently',
                'inconsistently', 'predictably', 'unpredictably',
                'certainly', 'definitely', 'probably', 'possibly',
                'maybe', 'perhaps', 'likely', 'unlikely', 'surely',
                'undoubtedly', 'clearly', 'obviously', 'apparently',
                'evidently', 'seemingly', 'presumably', 'supposedly',
                'reportedly', 'allegedly', 'accordingly', 'consequently',
                'therefore', 'thus', 'hence', 'so', 'because', 'since',
                'as', 'although', 'though', 'while', 'whereas', 'unless',
                'until', 'once', 'when', 'whenever', 'where', 'wherever',
                'why', 'how', 'what', 'which', 'who', 'whom', 'whose',
                'that', 'this', 'these', 'those', 'my', 'your', 'his',
                'her', 'its', 'our', 'their', 'mine', 'yours', 'hers',
                'ours', 'theirs', 'me', 'you', 'him', 'her', 'it',
                'us', 'them', 'myself', 'yourself', 'himself', 'herself',
                'itself', 'ourselves', 'yourselves', 'themselves',
                'someone', 'somebody', 'something', 'anyone', 'anybody',
                'anything', 'everyone', 'everybody', 'everything',
                'noone', 'nobody', 'nothing', 'each', 'both', 'either',
                'neither', 'all', 'any', 'some', 'many', 'few', 'several',
                'most', 'more', 'less', 'least', 'enough', 'too', 'very',
                'quite', 'rather', 'fairly', 'pretty', 'so', 'such',
                'as', 'than', 'like', 'about', 'above', 'across',
                'after', 'against', 'along', 'among', 'around', 'at',
                'before', 'behind', 'below', 'beneath', 'beside',
                'between', 'beyond', 'by', 'down', 'during', 'except',
                'for', 'from', 'in', 'inside', 'into', 'near', 'of',
                'off', 'on', 'onto', 'out', 'outside', 'over', 'past',
                'since', 'through', 'throughout', 'till', 'to', 'toward',
                'under', 'underneath', 'until', 'up', 'upon', 'with',
                'within', 'without', 'and', 'but', 'or', 'nor', 'for',
                'yet', 'so', 'although', 'because', 'if', 'since',
                'unless', 'until', 'when', 'where', 'while', 'after',
                'before', 'though', 'whether', 'while', 'why', 'how',
                'what', 'which', 'who', 'whom', 'whose', 'that', 'this',
                'these', 'those', 'a', 'an', 'the', 'my', 'your', 'his',
                'her', 'its', 'our', 'their', 'is', 'am', 'are', 'was',
                'were', 'be', 'been', 'being', 'have', 'has', 'had',
                'do', 'does', 'did', 'will', 'would', 'shall', 'should',
                'may', 'might', 'must', 'can', 'could', 'ought',
                'need', 'dare', 'used'
            )
            AND LENGTH(word) > 3
            GROUP BY word, channel_name
        )
        SELECT 
            word as product_term,
            SUM(mention_count) as mention_count,
            ARRAY_AGG(DISTINCT channel_name) as channels
        FROM filtered_words
        GROUP BY word
        ORDER BY mention_count DESC
        LIMIT :limit;
        """
        
        result = db.execute(query, {"limit": limit}).fetchall()
        
        return {
            "success": True,
            "message": f"Top {len(result)} products retrieved",
            "data": {
                "products": [
                    {
                        "product_term": row[0],
                        "mention_count": row[1],
                        "channels": row[2]
                    }
                    for row in result
                ]
            },
            "count": len(result)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching top products: {str(e)}")

@router.get("/visual-content", response_model=schemas.APIResponse)
async def get_visual_content_stats(db: Session = Depends(get_db)):
    """
    Get statistics about image usage across channels.
    
    Returns visual content analysis including image categories.
    """
    try:
        query = """
        SELECT 
            dc.channel_name,
            COUNT(fid.message_id) as total_images,
            SUM(CASE WHEN fid.image_category = 'promotional' THEN 1 ELSE 0 END) as promotional_count,
            SUM(CASE WHEN fid.image_category = 'product_display' THEN 1 ELSE 0 END) as product_display_count,
            SUM(CASE WHEN fid.image_category = 'lifestyle' THEN 1 ELSE 0 END) as lifestyle_count,
            SUM(CASE WHEN fid.image_category = 'other' THEN 1 ELSE 0 END) as other_count,
            ROUND(COUNT(fid.message_id) * 100.0 / COUNT(fm.message_id), 1) as image_percentage
        FROM marts.dim_channels dc
        LEFT JOIN marts.fct_messages fm ON dc.channel_key = fm.channel_key
        LEFT JOIN marts.fct_image_detections fid ON fm.message_id = fid.message_id
        GROUP BY dc.channel_name
        ORDER BY image_percentage DESC;
        """
        
        result = db.execute(query).fetchall()
        
        return {
            "success": True,
            "message": f"Visual content stats for {len(result)} channels",
            "data": {
                "channels": [
                    {
                        "channel_name": row[0],
                        "total_images": row[1],
                        "promotional_count": row[2],
                        "product_display_count": row[3],
                        "lifestyle_count": row[4],
                        "other_count": row[5],
                        "image_percentage": float(row[6]) if row[6] else 0.0
                    }
                    for row in result
                ]
            },
            "count": len(result)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching visual content stats: {str(e)}")