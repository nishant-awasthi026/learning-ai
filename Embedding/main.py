from sentence_transformers import SentenceTransformer,util

model = SentenceTransformer("all-miniLM-L6-v2")

text = "machine learning is fun"

res = model.encode(text)

print(res.shape)

v1 = model.encode("paid leaves")
v2 = model.encode("Jungle Safari")

consine_similarity = util.cos_sim(v1,v2)

print(consine_similarity)