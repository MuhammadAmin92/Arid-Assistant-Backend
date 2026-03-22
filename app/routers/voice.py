from fastapi import APIRouter, UploadFile, File, HTTPException
import os
import tempfile

router = APIRouter(prefix="/voice", tags=["Voice"])

@router.post("/transcribe")
async def transcribe_audio(audio: UploadFile = File(...)):
    """Transcribe audio to text"""
    print(f"🎤 Received file: {audio.filename}, type: {audio.content_type}")
    
    try:
        # Step 1: Check file extension
        allowed_extensions = [".mp3", ".wav", ".m4a", ".webm", ".ogg"]
        file_ext = os.path.splitext(audio.filename)[1].lower()
        print(f"📝 File extension: {file_ext}")
        
        if file_ext not in allowed_extensions:
            raise HTTPException(status_code=400, detail=f"Invalid file type: {file_ext}")
        
        # Step 2: Save temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as temp_audio:
            content = await audio.read()
            print(f"📦 Audio size: {len(content)} bytes")
            temp_audio.write(content)
            temp_audio_path = temp_audio.name
            print(f"💾 Saved to: {temp_audio_path}")
        
        # Step 3: Try to load faster-whisper
        try:
            from faster_whisper import WhisperModel
            print("✅ faster-whisper imported")
        except ImportError as e:
            print(f"❌ Import error: {e}")
            raise HTTPException(status_code=500, detail=f"faster-whisper not installed: {str(e)}")
        
        # Step 4: Load model
        try:
            print("🔄 Loading Whisper model...")
            model = WhisperModel("base", device="cpu", compute_type="int8")
            print("✅ Model loaded")
        except Exception as e:
            print(f"❌ Model loading error: {e}")
            raise HTTPException(status_code=500, detail=f"Model loading failed: {str(e)}")
        
        # Step 5: Transcribe
        try:
            print("🎯 Starting transcription...")
            segments, info = model.transcribe(temp_audio_path, beam_size=5)
            transcribed_text = " ".join([segment.text for segment in segments]).strip()
            print(f"✅ Transcription: {transcribed_text[:50]}...")
            
            # Clean up
            if os.path.exists(temp_audio_path):
                os.remove(temp_audio_path)
            
            return {
                "success": True,
                "text": transcribed_text,
                "language": info.language
            }
        except Exception as e:
            print(f"❌ Transcription error: {e}")
            print(f"Error type: {type(e)}")
            import traceback
            traceback.print_exc()
            raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@router.get("/test")
async def test_whisper():
    """Test if Whisper is working"""
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("base", device="cpu", compute_type="int8")
        return {
            "status": "ok",
            "message": "Whisper model loaded successfully",
            "model": "base"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }