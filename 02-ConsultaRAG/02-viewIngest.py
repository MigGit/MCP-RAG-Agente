import chromadb

# Ruta donde guardaste tu ChromaDB
client = chromadb.PersistentClient(path="./db")

# Ver colecciones existentes
collections = client.list_collections()

for col in collections:
    print("Colección:", col.name)

collection = client.get_collection("policies")

print("Cantidad de documentos:", collection.count())

#data = collection.peek(limit=5)

#print(data)

data = collection.get(
    limit=50,
    include=["documents", "metadatas"]
)

for idx, doc_id in enumerate(data["ids"]):
    print("\nID:", doc_id)
    print("Documento:", data["documents"][idx])
    print("Metadata:", data["metadatas"][idx])