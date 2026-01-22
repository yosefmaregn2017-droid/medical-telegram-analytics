"""
Object detection with YOLOv8 on Telegram images.
Categorizes images for data enrichment.
"""
import os
import csv
import json
from pathlib import Path
from datetime import datetime
from ultralytics import YOLO
from dotenv import load_dotenv

load_dotenv()

# Paths
BASE_DIR = Path(__file__).parent.parent
IMAGE_DIR = BASE_DIR / "data" / "raw" / "images"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "yolo"
OUTPUT_CSV = OUTPUT_DIR / "detections.csv"
OUTPUT_JSON = OUTPUT_DIR / "detections.json"

# Ensure output directory exists
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# YOLO model (using nano for speed)
MODEL_PATH = "yolov8n.pt"  # Will download automatically

# COCO class names (YOLOv8 default)
COCO_CLASSES = [
    'person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck', 'boat',
    'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench', 'bird', 'cat',
    'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'backpack',
    'umbrella', 'handbag', 'tie', 'suitcase', 'frisbee', 'skis', 'snowboard', 'sports ball',
    'kite', 'baseball bat', 'baseball glove', 'skateboard', 'surfboard', 'tennis racket',
    'bottle', 'wine glass', 'cup', 'fork', 'knife', 'spoon', 'bowl', 'banana', 'apple',
    'sandwich', 'orange', 'broccoli', 'carrot', 'hot dog', 'pizza', 'donut', 'cake', 'chair',
    'couch', 'potted plant', 'bed', 'dining table', 'toilet', 'tv', 'laptop', 'mouse',
    'remote', 'keyboard', 'cell phone', 'microwave', 'oven', 'toaster', 'sink', 'refrigerator',
    'book', 'clock', 'vase', 'scissors', 'teddy bear', 'hair drier', 'toothbrush'
]

def classify_image(detected_classes):
    """
    Classify image based on detected objects.
    Returns: category, detected_classes_str, confidence_avg
    """
    if not detected_classes:
        return 'other', '', 0.0
    
    # Check for relevant objects
    has_person = any('person' in cls for cls in detected_classes)
    has_product = any(cls in ['bottle', 'cup', 'container', 'box', 'package'] for cls in detected_classes)
    has_medical = any(cls in ['bottle', 'box', 'package'] for cls in detected_classes)  # Simple assumption
    
    # Classification logic
    if has_person and has_product:
        category = 'promotional'
    elif has_product and not has_person:
        category = 'product_display'
    elif has_person and not has_product:
        category = 'lifestyle'
    else:
        category = 'other'
    
    return category, '|'.join(detected_classes), 0.8  # Simplified confidence

def process_images():
    """Process all images in the image directory."""
    print("🔍 Loading YOLOv8 model...")
    model = YOLO(MODEL_PATH)
    
    # Find all images
    image_paths = list(IMAGE_DIR.rglob("*.jpg")) + list(IMAGE_DIR.rglob("*.png"))
    print(f"Found {len(image_paths)} images to process")
    
    if not image_paths:
        print("No images found. Run scraper first.")
        return
    
    results = []
    
    for i, img_path in enumerate(image_paths, 1):
        try:
            print(f"  [{i}/{len(image_paths)}] Processing {img_path.name}...")
            
            # Extract channel name and message ID from path
            channel_name = img_path.parent.name
            message_id = img_path.stem
            
            # Run detection
            detections = model(img_path, conf=0.25, verbose=False)
            
            # Extract detected classes
            detected_classes = []
            for det in detections:
                for box in det.boxes:
                    class_id = int(box.cls[0])
                    if class_id < len(COCO_CLASSES):
                        detected_classes.append(COCO_CLASSES[class_id])
            
            # Classify image
            category, detected_str, confidence = classify_image(detected_classes)
            
            # Prepare result
            result = {
                'image_path': str(img_path.relative_to(BASE_DIR)),
                'channel_name': channel_name,
                'message_id': int(message_id) if message_id.isdigit() else message_id,
                'detected_classes': detected_str,
                'confidence_avg': confidence,
                'image_category': category,
                'processed_at': datetime.now().isoformat()
            }
            results.append(result)
            
            print(f"    → Category: {category}, Detected: {detected_str[:50]}...")
            
        except Exception as e:
            print(f"    ❌ Error processing {img_path}: {e}")
            continue
    
    # Save results
    if results:
        # Save as CSV
        with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
        
        # Save as JSON
        with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n✅ Saved {len(results)} detections to:")
        print(f"   CSV: {OUTPUT_CSV}")
        print(f"   JSON: {OUTPUT_JSON}")
        
        # Print summary
        from collections import Counter
        categories = [r['image_category'] for r in results]
        cat_counts = Counter(categories)
        
        print("\n📊 Detection Summary:")
        for cat, count in cat_counts.items():
            print(f"  {cat}: {count} images ({count/len(results)*100:.1f}%)")
    
    else:
        print("❌ No images processed successfully.")

if __name__ == "__main__":
    print("=" * 60)
    print("YOLOv8 Object Detection - Image Enrichment")
    print("=" * 60)
    process_images()
    print("=" * 60)