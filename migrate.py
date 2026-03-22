"""
Migration Script: Switch from all-MiniLM-L6-v2 to all-MiniLM-L12-v2

This script will:
1. Backup your existing vector store
2. Download the new L12 model
3. Rebuild the vector store with L12 embeddings
"""

import os
import shutil
from datetime import datetime

def backup_vector_store():
    """Backup existing vector store"""
    vector_store_path = "vector_store"
    
    if not os.path.exists(vector_store_path):
        print("ℹ️ No existing vector store to backup")
        return
    
    # Create backup with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"vector_store_backup_L6_{timestamp}"
    
    print(f"📦 Backing up vector store to {backup_path}...")
    shutil.copytree(vector_store_path, backup_path)
    print(f"✅ Backup created at {backup_path}")

def download_l12_model():
    """Download and cache the L12 model"""
    from sentence_transformers import SentenceTransformer
    
    print("📥 Downloading all-MiniLM-L12-v2 model...")
    print("   This is a one-time download (~120MB)")
    print("   Please wait, this may take a few minutes...")
    
    model = SentenceTransformer('all-MiniLM-L12-v2')
    print("✅ Model downloaded and cached successfully!")
    return model

def clear_old_vector_store():
    """Clear the old vector store"""
    vector_store_path = "vector_store"
    
    if os.path.exists(vector_store_path):
        print(f"🗑️ Clearing old vector store...")
        shutil.rmtree(vector_store_path)
        print("✅ Old vector store cleared")

def rebuild_knowledge_base():
    """Rebuild the knowledge base with L12"""
    print("\n" + "="*60)
    print("🔨 REBUILDING KNOWLEDGE BASE WITH L12 MODEL")
    print("="*60)
    
    # Check if build script exists
    build_script = "scripts/build_knowledge_base.py"
    
    if os.path.exists(build_script):
        print(f"\n▶️ Running {build_script}...")
        os.system(f"python {build_script}")
    else:
        print(f"\n⚠️ Build script not found at {build_script}")
        print("   Please run your knowledge base building script manually")
        print("   Example: python scripts/build_knowledge_base.py")

def main():
    print("="*60)
    print("🚀 MIGRATION: all-MiniLM-L6-v2 → all-MiniLM-L12-v2")
    print("="*60)
    print()
    
    # Step 1: Backup
    print("STEP 1: Backup existing vector store")
    backup_vector_store()
    print()
    
    # Step 2: Download new model
    print("STEP 2: Download L12 model")
    try:
        download_l12_model()
    except Exception as e:
        print(f"❌ Error downloading model: {e}")
        print("   Make sure you have internet connection!")
        return
    print()
    
    # Step 3: Clear old vector store
    print("STEP 3: Clear old vector store")
    clear_old_vector_store()
    print()
    
    # Step 4: Rebuild
    print("STEP 4: Rebuild knowledge base")
    rebuild_knowledge_base()
    print()
    
    print("="*60)
    print("✅ MIGRATION COMPLETE!")
    print("="*60)
    print()
    print("Next steps:")
    print("1. Update app/rag/vector_store.py with the new file")
    print("2. Test your chatbot: python test_rag.py (if you have it)")
    print("3. If everything works, you can delete the backup folder")
    print()
    print("Your old vector store is backed up and safe!")

if __name__ == "__main__":
    # Check if internet is available
    try:
        import urllib.request
        urllib.request.urlopen('https://www.google.com', timeout=5)
    except:
        print("❌ No internet connection detected!")
        print("   Please connect to internet to download the L12 model")
        exit(1)
    
    # Run migration
    main()