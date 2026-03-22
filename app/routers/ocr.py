from fastapi import APIRouter, UploadFile, File, HTTPException
import easyocr
import os
import tempfile
from PIL import Image
import numpy as np

router = APIRouter(prefix="/ocr", tags=["OCR"])

# Initialize EasyOCR reader (English and Urdu support)
# Only loads once when server starts
reader = easyocr.Reader(['en', 'ur'], gpu=False)

@router.post("/extract-text")
async def extract_text_from_image(image: UploadFile = File(...)):
    """
    Extract text from uploaded image using EasyOCR
    Supports: jpg, jpeg, png, bmp, webp
    """
    try:
        # Validate file type
        allowed_extensions = [".jpg", ".jpeg", ".png", ".bmp", ".webp"]
        file_ext = os.path.splitext(image.filename)[1].lower()
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
            )
        
        print(f"📷 Processing image: {image.filename}")
        
        # Save uploaded image to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as temp_image:
            content = await image.read()
            temp_image.write(content)
            temp_image_path = temp_image.name
        
        try:
            # Read image
            img = Image.open(temp_image_path)
            img_array = np.array(img)
            
            print(f"🔍 Extracting text with EasyOCR...")
            
            # Extract text using EasyOCR
            results = reader.readtext(img_array)
            
            # Combine all detected text
            extracted_text = ""
            for detection in results:
                text = detection[1]  # detection[0] is bbox, detection[1] is text, detection[2] is confidence
                confidence = detection[2]
                
                # Only include text with confidence > 0.3
                if confidence > 0.3:
                    extracted_text += text + " "
            
            extracted_text = extracted_text.strip()
            
            print(f"✅ Extracted text: {extracted_text[:100]}...")
            
            # Clean up
            if os.path.exists(temp_image_path):
                os.remove(temp_image_path)
            
            if not extracted_text:
                return {
                    "success": True,
                    "text": "",
                    "message": "No text detected in image"
                }
            
            return {
                "success": True,
                "text": extracted_text,
                "detections": len(results)
            }
            
        except Exception as e:
            # Clean up on error
            if os.path.exists(temp_image_path):
                os.remove(temp_image_path)
            raise e
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ OCR Error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"OCR failed: {str(e)}"
        )

@router.get("/status")
async def get_ocr_status():
    """Check if OCR is working"""
    return {
        "status": "ready",
        "languages": ["en", "ur"],
        "engine": "EasyOCR"
    }