import re
import unicodedata

import torch
import chromadb
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForCausalLM, AutoTokenizer, TextStreamer

MODEL_ID = "LiquidAI/LFM2.5-1.2B-Instruct"
DB_PATH = "./db"
COLLECTION_NAME = "policies"
EMBEDDER_MODEL = "all-MiniLM-L6-v2"
# cos = 1 - 1.3/2 = 0.35
# +/-35% de similitud (distancia) para aceptar una coincidencia
DISTANCIA_MAXIMA = 1.3  # umbral de similitud (distancia) para aceptar una coincidencia

print("Cargando modelo y tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    device_map="auto",       # usa tu GPU automáticamente
    dtype=torch.bfloat16,    # liviano, ideal para 12GB
)

print("Cargando base de datos vectorial (ChromaDB)...")
chroma_client = chromadb.PersistentClient(path=DB_PATH)
collection = chroma_client.get_collection(COLLECTION_NAME)
embedder = SentenceTransformer(EMBEDDER_MODEL)
print(f"  - Documentos en colección '{COLLECTION_NAME}': {collection.count()}\n")


def normalizar(texto: str) -> str:
    """Quita acentos y pasa a minúsculas para comparar nombres."""
    if not texto:
        return ""
    sin_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sin_acentos.strip().lower()


def extraer_nombre(pregunta: str) -> str:
    """Extrae el nombre consultado de una pregunta tipo '¿X es un Pokémon o medicamento?'."""
    match = re.search(r"¿?\s*([A-Za-záéíóúñüÁÉÍÓÚÑÜ]+)\s+es\s+un", pregunta, re.IGNORECASE)
    if match:
        return match.group(1).strip()

    palabras = [
        p.strip("¿?")
        for p in pregunta.split()
        if p.strip("¿?").lower() not in ("es", "un", "pokemon", "pokémon", "medicamento", "o")
    ]
    return palabras[0] if palabras else ""


def buscar_en_chromadb(nombre: str, top_k: int = 1):
    """Busca el nombre en la base vectorial y devuelve el mejor match si coincide."""
    embedding = embedder.encode(nombre).tolist()
    resultados = collection.query(
        query_embeddings=[embedding],
        n_results=top_k,
        include=["documents", "distances", "metadatas"],
    )

    if not resultados["documents"] or not resultados["documents"][0]:
        return None

    distancia = resultados["distances"][0][0]
    metadata = resultados["metadatas"][0][0]
    nombre_encontrado = metadata.get("nombre")

    # La búsqueda por embedding solo trae el más "parecido", no garantiza que sea
    # el mismo nombre (ej. "Celexa" puede acercarse a "Celebi"), por eso se exige
    # coincidencia exacta (normalizada) además del umbral de distancia.
    coincide = normalizar(nombre) == normalizar(nombre_encontrado)
    if coincide and distancia < DISTANCIA_MAXIMA:
        return {"indice": metadata.get("indice"), "nombre": nombre_encontrado, "distancia": distancia}
    return None


def construir_prompt(pregunta: str) -> str:
    """Recupera contexto en ChromaDB (RAG) y arma el prompt final para el modelo."""
    nombre = extraer_nombre(pregunta)
    match = buscar_en_chromadb(nombre)

    if match:
        return (
            "Contexto recuperado de la base de datos de Pokémon:\n"
            f"Índice: {match['indice']}, Nombre: {match['nombre']}\n\n"
            f"Pregunta: {pregunta}\n"
            f"Responde usando el contexto: confirma que \"{nombre}\" es un Pokémon "
            "y muestra su índice y nombre exactos."
        )

    return (
        f"Se buscó \"{nombre}\" en la base de datos de Pokémon y no se encontró ninguna coincidencia.\n\n"
        f"Pregunta: {pregunta}\n"
        f"Responde indicando que \"{nombre}\" no es un Pokémon registrado y que probablemente "
        "corresponda a otra cosa (por ejemplo, un medicamento)."
    )


preguntas = [
    ["¿Cresselia es un Pokémon o medicamento?", "Pokémon 488;Cresselia;Legendario,Levitación;Sus alas semejantes a un velo"],
    ["¿Celexa es un Pokémon o medicamento?", "Nombre de medicamento citalopram, antidepresivo"],
    ["¿Clasteon es un Pokémon o medicamento?", "Nombre de medicamento ácido clodrónico;frenar la destrucción del tejido óseo"],
    ["¿Nincada es un Pokémon o medicamento?", "Pokémon 290;Nincada;tipo Bicho y Tierra"],
    ["¿Arctozolt es un Pokémon o medicamento?", "Pokémon 881;Arctozolt;tipo Eléctrico y Hielo"],
    ["¿Basculin es un Pokémon o medicamento?", "Pokémon 550;Basculin;tipo Agua"],
    ["¿Geodon es un Pokémon o medicamento?", "Nombre de medicamento;ziprasidona,medicamento antipsicótico"],
    ["¿Calyrex es un Pokémon o medicamento?", "Pokémon 898;Calyrex;tipo Psíquico / Planta"],
    ["¿Blacephalon es un Pokémon o medicamento?", "Pokémon 806;Blacephalon;tipo Fuego y Fantasma"],
    ["¿Firazyr es un Pokémon o medicamento?", "Nombre de medicamento;icatibant;para ataques agudos de angioedema hereditario"],
]

for i, pregunta in enumerate(preguntas, 1):
    print("-" * 70)
    print(f"\n{i}. Pregunta: {pregunta[0]} - ({pregunta[1]})\n")

    # Paso RAG: recuperar contexto relevante de ChromaDB antes de generar
    prompt_rag = construir_prompt(pregunta[0])

    # formato de chat (ChatML-like)
    messages = [
        {"role": "user", "content": prompt_rag}
    ]

    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        return_tensors="pt",
        return_dict=True,          # <- fuerza a que devuelva input_ids + attention_mask
    ).to(model.device)

    streamer = TextStreamer(tokenizer, skip_prompt=True)

    output = model.generate(
        **inputs,                  # <- desempaqueta input_ids y attention_mask
        max_new_tokens=200,
        temperature=0.3,
        streamer=streamer,
    )
