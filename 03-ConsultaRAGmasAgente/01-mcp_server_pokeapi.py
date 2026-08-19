"""Servidor MCP que expone una herramienta para consultar la PokeAPI.

El agente (02-Consulta_Pokemon_Agente.py) invoca este servidor por stdio
sólo cuando decide que hace falta complementar la respuesta del RAG con
información en vivo de un Pokémon.
"""

import requests
from mcp.server.mcpserver import MCPServer

POKEAPI_URL = "https://pokeapi.co/api/v2/pokemon/{nombre}"

mcp = MCPServer("pokeapi")


@mcp.tool()
def consultar_pokemon_api(nombre: str) -> dict:
    """Consulta la PokeAPI y devuelve tipos, habilidades, altura, peso y experiencia base de un Pokémon."""
    respuesta = requests.get(POKEAPI_URL.format(nombre=nombre.strip().lower()), timeout=10)

    if respuesta.status_code != 200:
        return {
            "encontrado": False,
            "error": f"PokeAPI respondió con estado {respuesta.status_code} para '{nombre}'",
        }

    datos = respuesta.json()
    return {
        "encontrado": True,
        "nombre": datos.get("name"),
        "altura_dm": datos.get("height"),
        "peso_hg": datos.get("weight"),
        "experiencia_base": datos.get("base_experience"),
        "tipos": [t["type"]["name"] for t in datos.get("types", [])],
        "habilidades": [a["ability"]["name"] for a in datos.get("abilities", [])],
    }


if __name__ == "__main__":
    mcp.run()
