from pinecone import Pinecone, ServerlessSpec
import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))

# Create or connect to index
index_name = "my-rag-index"

# Check if index exists, create if not
if index_name not in pc.list_indexes().names():
    pc.create_index(
        name=index_name,
        dimension=384,  # Must match your embedding model's dimension
        metric="cosine",  # or "euclidean" or "dotproduct"
        spec=ServerlessSpec(
            cloud="aws",
            region="us-east-1"
        )
    )

# Connect to the index
index = pc.Index(index_name)
model = SentenceTransformer("all-MiniLM-L6-v2")

# FIX 1: Pass string directly, not in a list, and convert to list
text = "Q4 Sales by Region"
embedding = model.encode(text).tolist()  # Convert numpy array to list

vectors = [{
    "id": "A",
    "values": embedding,  # Now it's a flat list of 384 floats
    "metadata": {"genre": "financial", "year": 2025, "text": text}
}]

# FIX 2: Namespace should match exactly (case-sensitive)
namespace = "sales-embeddings"
index.upsert(vectors=vectors, namespace=namespace)

# FIX 3: Query with same namespace and correct encoding
query_text = "Sales of Q4"
query_embedding = model.encode(query_text).tolist()  # Convert to list

results = index.query(
    namespace=namespace,  # Must match upsert namespace exactly
    vector=query_embedding,  # Already a flat list now
    top_k=1,
    include_metadata=True,
    include_values=False
)

print(results)