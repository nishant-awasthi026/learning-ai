from sentence_transformers import SentenceTransformer
import os
from pathlib import Path
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

text = "Nishant is AI Engineer"
model = SentenceTransformer("all-MiniLM-L6-V2")
EncodedText = model.encode(text)

load_dotenv()

QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
if not QDRANT_API_KEY or not QDRANT_URL:
    raise ValueError("Qdrant Connection keys and url are invalid")


#connection to client
client = QdrantClient(
    url = QDRANT_URL,
    api_key = QDRANT_API_KEY
)

#create collection
CollectionName = "Testing"
EmbeddingSize = 384

    #delete_collection if already exist - it encourges us to be updated
if client.collection_exists(CollectionName):
    client.delete_collection(CollectionName)
    print("collections is deleted beacuse it already exists")

    #create_collection
client.create_collection(
    collection_name = CollectionName,
    vectors_config = VectorParams(
        size = EmbeddingSize,
        distance = Distance.COSINE,
    )
)

#Create Qdrant Points
points = []
point = PointStruct(
    id = 1,
    vector = EncodedText,
    payload = {
        "tag" : "this is testing tag"
    }
)
points.append(point)

#upload + insert into qdrant db
client.upsert(
    collection_name = CollectionName,
    points = points
)

#search Qdrant
def search(query,top_k=3):
    queryVector = model.encode(query)

    results = client.query_points(
        collection_name = CollectionName,
        query = queryVector,
        limit = top_k,
        with_payload = True
    ).points
    return results

#run it
if __name__ == "__main__" :
    res = search("who is nishant?")
    print(res)
    for res in res:
        print("Score:", res.score)
        print("Payload:", res.payload)