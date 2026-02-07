import sys
import os
from pathlib import Path
import faiss
import pickle
import json
import numpy as np

# Add app to path
sys.path.append(os.getcwd())

def inspect_vector_store():
    print("🔍 Inspecting Vector Store...")
    
    index_path = Path("data/faiss_index")
    index_file = index_path / "faiss.index"
    metadata_file = index_path / "metadata.json"
    id_map_file = index_path / "id_map.pkl"
    
    if not index_file.exists():
        print("❌ FAISS index file not found!")
        return

    # Load Index
    index = faiss.read_index(str(index_file))
    print(f"✅ Index loaded. Total vectors: {index.ntotal}")
    
    if index.ntotal == 0:
        print("⚠️ Index is empty!")
        return

    # Load Metadata
    with open(metadata_file, "r") as f:
        metadata = json.load(f)
    print(f"✅ Metadata loaded. Entries: {len(metadata)}")
    
    # Load ID Map
    with open(id_map_file, "rb") as f:
        id_map = pickle.load(f)
    print(f"✅ ID Map loaded.")
    print(f"   - Next ID: {id_map.get('next_id')}")
    print(f"   - Chunk map size: {len(id_map.get('chunk_id_to_faiss_id', {}))}")
    print(f"   - Index map size: {len(id_map.get('faiss_index_to_id', []))}")
    
    # Check mapping consistency
    faiss_index_to_id = id_map.get('faiss_index_to_id', [])
    print(f"\n📊 Mapping Check:")
    if len(faiss_index_to_id) != index.ntotal:
        print(f"❌ Mismatch! Index has {index.ntotal} vectors but mapping has {len(faiss_index_to_id)} entries.")
    else:
        print(f"✅ Mapping size matches index size.")
        
    # Sample check
    print("\n📝 Sample Entries:")
    for i in range(min(5, len(faiss_index_to_id))):
        faiss_id = faiss_index_to_id[i]
        meta = metadata.get(str(faiss_id))
        print(f"   [{i}] -> FAISS ID {faiss_id}: {meta.get('document_name') if meta else 'MISSING METADATA'} (Page {meta.get('page_number')})")

    # Test Search
    print("\n🧪 Test Search:")
    # Create a dummy vector (just to see if search works)
    dummy_vec = np.random.rand(1, 384).astype(np.float32)
    distances, indices = index.search(dummy_vec, 5)
    
    print(f"   Query shape: {dummy_vec.shape}")
    print(f"   Results (Indices): {indices[0]}")
    print(f"   Results (Distances): {distances[0]}")
    
    for idx in indices[0]:
        if idx == -1: continue
        if idx < len(faiss_index_to_id):
            mapped_id = faiss_index_to_id[idx]
            meta = metadata.get(str(mapped_id))
            print(f"   - Index {idx} -> ID {mapped_id} -> {meta.get('document_name') if meta else 'MISSING'}")
        else:
            print(f"   - Index {idx} -> OUT OF BOUNDS")

if __name__ == "__main__":
    inspect_vector_store()
