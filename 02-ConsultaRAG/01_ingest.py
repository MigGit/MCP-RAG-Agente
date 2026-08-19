import os
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import csv

# Inicializa vector DB
client = chromadb.PersistentClient(path=".\db")
collection = client.get_or_create_collection(name="policies")

#all-MiniLM-L6-v2 es un popular modelo ligero de embeddings (incrustaciones)
#de oraciones y párrafos. Convierte textos en vectores numéricos densos de 384 
#dimensiones que capturan su significado semántico
embedder = SentenceTransformer("all-MiniLM-L6-v2")

def read_csv(file_path):
    print("Cargando: "+file_path+"\n")
    text = ""
    with open(file_path, newline='') as csvfile:
        reader = csv.reader(csvfile, delimiter=';')
        for row in reader:
            text += row[0] + ";" + row[1] + "\n"
    return text

folder = "./02-ConsultaRAG/Db_Lista_de_Pokemon"
for file in os.listdir(folder):
    if file.endswith(".csv"):
        full = os.path.join(folder, file)
        print("Cargando: "+full+"\n")
        
        # Indexar cada Pokémon individualmente
        pokemon_count = 0
        with open(full, newline='') as csvfile:
            reader = csv.reader(csvfile, delimiter=';')
            for row in reader:
                if len(row) >= 2:
                    idx = row[0].strip()
                    nombre = row[1].strip()
                    
                    # Crear documento con índice y nombre
                    documento = f"Índice: {idx} | Nombre: {nombre}"
                    
                    # Vectorizar
                    emb = embedder.encode(documento).tolist()
                    
                    # Almacenar en ChromaDB
                    collection.add(
                        ids=[f"{file}-{idx}"],
                        embeddings=[emb],
                        documents=[documento],
                        metadatas=[{"indice": idx, "nombre": nombre}]
                    )
                    pokemon_count += 1
        
        print(f"✓ {pokemon_count} Pokémon indexados\n")

print("Ingesta completa.")