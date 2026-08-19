import asyncio
import json
import os
import re
import sys
import unicodedata

import torch
import chromadb
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForCausalLM, AutoTokenizer, TextStreamer

MODEL_ID = "LiquidAI/LFM2.5-1.2B-Instruct"
DB_PATH = "./db"
COLLECTION_NAME = "policies"
EMBEDDER_MODEL = "all-MiniLM-L6-v2"
# cos = 1 - 1.3/2 = 0.35
# +/-35% de similitud (distancia) para aceptar una coincidencia
DISTANCIA_MAXIMA = 1.3  # umbral de similitud (distancia) para aceptar una coincidencia

MCP_SERVER_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "01-mcp_server_pokeapi.py")
MCP_TOOL_NAME = "consultar_pokemon_api"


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


def agente_decide_consultar_mcp(match) -> bool:
    """El agente decide si vale la pena llamar al MCP de PokeAPI.

    Sólo tiene sentido complementar la respuesta con datos en vivo cuando el
    RAG ya confirmó que el nombre corresponde a un Pokémon; si no hubo match
    (probablemente es un medicamento u otra cosa), se evita una llamada de
    red innecesaria.
    """
    return match is not None


async def consultar_pokeapi_via_mcp(session: ClientSession, nombre: str) -> dict | None:
    """Invoca la herramienta del MCP y normaliza su resultado a un dict."""
    try:
        resultado = await session.call_tool(MCP_TOOL_NAME, {"nombre": nombre})
    except Exception as exc:
        print(f"[Agente] Error al invocar el MCP de PokeAPI: {exc}")
        return None

    if resultado.structured_content is not None:
        return resultado.structured_content

    for bloque in resultado.content:
        texto = getattr(bloque, "text", None)
        if texto:
            try:
                return json.loads(texto)
            except json.JSONDecodeError:
                continue
    return None


def construir_prompt(pregunta: str, match, info_api: dict | None) -> str:
    """Arma el prompt final combinando el contexto del RAG con la info de la PokeAPI (si el agente la consultó)."""
    nombre = extraer_nombre(pregunta)

    if match and info_api and info_api.get("encontrado"):
        tipos = ", ".join(info_api.get("tipos") or []) or "desconocido"
        habilidades = ", ".join(info_api.get("habilidades") or []) or "desconocidas"
        return (
            "Contexto recuperado de la base de datos de Pokémon (RAG):\n"
            f"Índice: {match['indice']}, Nombre: {match['nombre']}\n\n"
            "Información adicional obtenida en vivo desde la PokeAPI (agente + MCP):\n"
            f"Tipo(s): {tipos}\n"
            f"Habilidades: {habilidades}\n"
            f"Altura: {info_api.get('altura_dm')} dm, Peso: {info_api.get('peso_hg')} hg\n"
            f"Experiencia base: {info_api.get('experiencia_base')}\n\n"
            f"Pregunta: {pregunta}\n"
            f"Responde usando el contexto: confirma que \"{nombre}\" es un Pokémon, muestra su "
            "índice y nombre exactos, y complementa la respuesta resumiendo su tipo y habilidades."
        )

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


async def main():
    print("Cargando modelo y tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        device_map="auto",       # usa tu GPU automáticamente
        dtype=torch.bfloat16,    # liviano, ideal para 12GB
    )

    print("Cargando base de datos vectorial (ChromaDB)...")
    global collection, embedder
    chroma_client = chromadb.PersistentClient(path=DB_PATH)
    collection = chroma_client.get_collection(COLLECTION_NAME)
    embedder = SentenceTransformer(EMBEDDER_MODEL)
    print(f"  - Documentos en colección '{COLLECTION_NAME}': {collection.count()}\n")

    server_params = StdioServerParameters(command=sys.executable, args=[MCP_SERVER_SCRIPT])

    print("Iniciando agente MCP de PokeAPI...")
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("Agente conectado al MCP de PokeAPI.\n")

            for i, pregunta in enumerate(preguntas, 1):
                print("-" * 70)
                print(f"\n{i}. Pregunta: {pregunta[0]} - ({pregunta[1]})\n")

                # Paso RAG: recuperar contexto relevante de ChromaDB
                nombre = extraer_nombre(pregunta[0])
                match = buscar_en_chromadb(nombre)

                # Paso Agente: evaluar si hace falta complementar con el MCP de PokeAPI
                info_api = None
                if agente_decide_consultar_mcp(match):
                    print(f"[Agente] \"{match['nombre']}\" fue confirmado como Pokémon por el RAG -> consultando MCP PokeAPI...")
                    info_api = await consultar_pokeapi_via_mcp(session, match["nombre"])
                    if info_api and info_api.get("encontrado"):
                        print(f"[Agente] PokeAPI respondió -> tipos: {info_api.get('tipos')}, habilidades: {info_api.get('habilidades')}\n")
                    else:
                        print("[Agente] La PokeAPI no devolvió información adicional para este nombre.\n")
                else:
                    print(f"[Agente] \"{nombre}\" no coincide con ningún Pokémon en el RAG -> no se consulta el MCP.\n")

                prompt_rag = construir_prompt(pregunta[0], match, info_api)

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

                model.generate(
                    **inputs,                  # <- desempaqueta input_ids y attention_mask
                    max_new_tokens=220,
                    temperature=0.3,
                    streamer=streamer,
                )


if __name__ == "__main__":
    asyncio.run(main())
