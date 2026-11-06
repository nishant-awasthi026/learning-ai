from sentence_transformers import SentenceTransformer, util

#model = SentenceTransformer("all-MiniLM-L6-v2")
#model = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B")
model = SentenceTransformer("BAAI/bge-small-en-v1.5")


query = "paid leaves"

sentences = [
    "paid leaves",                       
    "employee paid leave policy",        
    "annual leave entitlement",
    "holidays" ,          
    "Jungle Safari",                     
    "The planets orbit the Sun",          
]

query_embedding = model.encode(query, convert_to_tensor=True)
sentence_embeddings = model.encode(sentences, convert_to_tensor=True)

scores = util.cos_sim(query_embedding, sentence_embeddings)[0]

for sentence, score in sorted(
    zip(sentences, scores.tolist()),
    key=lambda item: item[1],
    reverse=True
):
    print(f"{score:.4f} | {sentence}")