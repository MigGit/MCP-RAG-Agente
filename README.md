# MCP-RAG-Agente

Ejemplo de MCP - RAG y Agente, Usando Pokemones

Prueba de Modelo que alucina respuestas mejora, las consultas específicas con un RAG.
Para posteriormente Complementar la repuesta con un MCP usando un agente.

## Requerimientos

Para este ejemplo se utilizó Python 3.11.9 y se deben instalar todas estas librerías

Actualizar el pip

```sh
python.exe -m pip install --upgrade pip
py -m pip install --upgrade pip
```

## Enviromen

Creación de ambiente de ejecución, para la carga de las librerías sin afectar el ambiente principal

```sh
#Crear enviromen
python -m venv env_mcp-rag-agente
# o
py -m venv env_mcp-rag-agente

# Linux
    # Activa Enviroment
    source env_mcp-rag-agente/Scripts/activate 

# Windows CMD
    # Activa Enviroment
    env_mcp-rag-agente\Scripts\activate.bat
    # Desactiva Enviroment
    env_mcp-rag-agente\Scripts\deactivate.bat

# Windows PowerShell
    # Acyivar powershell
    Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
    # Activa Enviroment
    env_mcp-rag-agente\Scripts\Activate.ps1
    # Desactiva Enviroment
    env_mcp-rag-agente\Scripts\deactivate.ps1
```

## Instalación de Dependencias

Una vez activado el entorno virtual:

```sh
# Instalar las dependencias
pip install -r requirements.txt --upgrade
```

## Posible problema (Windows Control inteligente de aplicaciones)

 Configuración > Privacidad y seguridad > Seguridad de Windows > Control de aplicaciones y navegador > Smart App Control. Si dice 'Activado'
 Si esta 'Activado' bloquea binarios que Windows no reconoce como confiables, y los DLL de torch suelen caer en esa categoría.

## Idea de este proyecto

Se seleccionó un modelo local que alucina con 10 preguntas sobre nombre de Pokémon o medicamento

Las preguntas son:

"¿los siguientes nombres corresponden al nombre de un Pokémon o es el nombre de un remedio, Cresselia?" -  Pokémon 488;Cresselia
"¿celexa Pokémon o medicamento?" - nombre de medicamento
"¿clasteon Pokémon o medicamento?" - nombre de medicamento
"¿nincada Pokémon o medicamento?" - Pokémon 290;Nincada
"¿arctozolt Pokémon o medicamento?" - Pokémon 881;Arctozolt
"¿basculin Pokémon o medicamento?" - Pokémon 550;Basculin
"¿geodon Pokémon o medicamento?" - nombre de medicamento
"¿calyrex Pokémon o medicamento?" - Pokémon 898;Calyrex
"¿Blacephalon Pokémon o medicamento?" - Pokémon 806;Blacephalon
"¿Firazyr Pokémon o medicamento?" - nombre de medicamento

 - La primera fase es consultar el modelo sin integrar nada
 - La segunda fase es verctorizar la lista completa de nombres de Pokémon
 - Con la lista vectorizada integrarla con un RAG y repetir las mismas preguntas

## Consultas Pokémon directas a un modelo (Fase 1)

### Consulta Pokémon

Ejecuta el programa para validar si es un Pokémon o un nombre de remedio, son 10 preguntas que este modelo responde de forma irregular y con muchas alucinaciones (modelo sin modificar ni complementar):

```sh
python .\01-ConsultaModelLFM2.5\Consulta_Pokemon.py
```
Más detalle en [01-ConsultaModelLFM2.5/README.md](01-ConsultaModelLFM2.5/README.md).

## Consulta Pokémones complementado con RAG

En el directorio **./02-ConsultaRAG/Db_Lista_de_Pokemon** se encuentra la lista completa de Pokémon, que sé vectorizada para el uso de RAG
Este contenido proviene de wikidex.net.

### ingesta

Para alimentar el modelo con los datos de Pokémon mediante el RAG se toma la lista de nombres e índice asociado al Pokémon a una base chromadb, se vectoriza la información usando el modelo "all-MiniLM-L6-v2"
Para ejecutar la ingesta y generar la base de datos se debe ejecutar:

```sh
py .\02-ConsultaRAG\01_ingest.py
py .\02-ConsultaRAG\02-viewIngest.py
```

### Consulta Con RAG

Ahora la respuesta se complementa con la búsqueda en la base vectorial chromadb, cargada en el paso anterior con la lista completa de nombres de Pokémon y sus códigos.

```sh
py .\02-ConsultaRAG\03-Consulta_Pokemon.py
```
Más detalle en [02-ConsultaRAG/README.md](02-ConsultaRAG/README.md).

## Consulta Pokémon complementada con RAG + Agente (MCP) (Fase 3)

Se reutiliza la misma base vectorial del paso anterior y se agrega un agente que evalúa,
para cada pregunta, si conviene complementar la respuesta consultando en vivo la
[PokeAPI](https://pokeapi.co/) a través de un servidor MCP. El agente solo llama al MCP
cuando el RAG confirmó que el nombre corresponde a un Pokémon; si no, evita la llamada.

## Cómo funciona

1. **RAG**: se busca el nombre en ChromaDB, igual que en el paso 2.
2. **Agente**: evalúa el resultado del RAG.
   - Si el nombre **fue confirmado como Pokémon**, decide que vale la pena consultar
     la PokeAPI y llama a la herramienta `consultar_pokemon_api` del servidor MCP.
   - Si el nombre **no coincidió** con ningún Pokémon (probablemente es un
     medicamento), el agente omite la llamada al MCP para no hacer una consulta
     de red innecesaria.
3. **MCP**: `01-mcp_server_pokeapi.py` expone la herramienta que golpea la PokeAPI y
   devuelve tipo(s), habilidades, altura, peso y experiencia base.
4. El resultado (RAG + PokeAPI, cuando aplica) se combina en el prompt final que
   recibe el modelo local para generar la respuesta.

El servidor MCP se lanza automáticamente como subproceso (stdio) desde el script del
agente; no hace falta ejecutarlo por separado.

## Requisitos previos

Este paso reutiliza la base vectorial generada en el paso 2 (`./db`). Si aún no existe:

```sh
py .\02-ConsultaRAG\01_ingest.py
```

También requiere acceso a internet para consultar `https://pokeapi.co`.

## Ejecución

```sh
py .\03-ConsultaRAGmasAgente\02-Consulta_Pokemon_Agente.py
```

Más detalle en [03-ConsultaRAGmasAgente/README.md](03-ConsultaRAGmasAgente/README.md).