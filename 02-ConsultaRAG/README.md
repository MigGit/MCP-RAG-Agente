# Consulta Pokemon Con RAG

Ahora la respuesta se complementa con la busqueda en la base bectorial chromadb, cargada en el paso anterior con la lista completa de nombres de pokemon y sus codigos.

```sh
# Carga chromadb
py .\02-ConsultaRAG\01_ingest.py
# Realiza las 10 preguntas
py .\02-ConsultaRAG\03-Consulta_Pokemon.py
```

# Respeustas

```
1. Pregunta: ¿Cresselia es un Pokémon o medicamento? - (Pokémon 488;Cresselia;Legendario,Levitación;Sus alas semejantes a un velo)

[transformers] The following generation flags are not valid and may be ignored: ['temperature']. Set `TRANSFORMERS_VERBOSITY=info` for more details.
Cresselia es un Pokémon. Su índice en la base de datos es 488 y su nombre exacto es "Cresselia".<|im_end|>
----------------------------------------------------------------------

2. Pregunta: ¿Celexa es un Pokémon o medicamento? - (Nombre de medicamento citalopram, antidepresivo)

Celexa no es un Pokémon registrado en la base de datos de Pokémon. Probablemente corresponda a un medicamento, ya que es un nombre común para fármacos que se utilizan en la medicina.<|im_end|>
----------------------------------------------------------------------

3. Pregunta: ¿Clasteon es un Pokémon o medicamento? - (Nombre de medicamento ácido clodrónico;frenar la destrucción del tejido óseo)

Clasteon no es un Pokémon registrado en la base de datos de Pokémon. Es posible que sea un medicamento o una sustancia no reconocida en el universo de Pokémon. Por lo tanto, probablemente corresponda a otra cosa, como un medicamento.<|im_end|>
----------------------------------------------------------------------

4. Pregunta: ¿Nincada es un Pokémon o medicamento? - (Pokémon 290;Nincada;tipo Bicho y Tierra)

Nincada es un Pokémon. Su índice en la base de datos es 290 y su nombre exacto es "Nincada".<|im_end|>
----------------------------------------------------------------------

5. Pregunta: ¿Arctozolt es un Pokémon o medicamento? - (Pokémon 881;Arctozolt;tipo Eléctrico y Hielo)

Arctozolt es un Pokémon. Su índice en la base de datos es 881 y su nombre exacto es Arctozolt.<|im_end|>
----------------------------------------------------------------------

6. Pregunta: ¿Basculin es un Pokémon o medicamento? - (Pokémon 550;Basculin;tipo Agua)

Basculin es un Pokémon. Su índice en la base de datos es 550 y su nombre exacto es **Basculin**.<|im_end|>
----------------------------------------------------------------------

7. Pregunta: ¿Geodon es un Pokémon o medicamento? - (Nombre de medicamento;ziprasidona,medicamento antipsicótico)

Geodon no es un Pokémon registrado en la base de datos de Pokémon. Es posible que haya sido un error en la búsqueda o que se refiera a otro tipo de información, como un medicamento. En ese caso, probablemente corresponda a otra cosa, como un tratamiento o sustancia.<|im_end|>
----------------------------------------------------------------------

8. Pregunta: ¿Calyrex es un Pokémon o medicamento? - (Pokémon 898;Calyrex;tipo Psíquico / Planta)

Según el contexto proporcionado, "Calyrex" es un Pokémon y su índice es 898.<|im_end|>
----------------------------------------------------------------------

9. Pregunta: ¿Blacephalon es un Pokémon o medicamento? - (Pokémon 806;Blacephalon;tipo Fuego y Fantasma)

Blacephalon es un Pokémon. Su índice en la base de datos es 806 y su nombre exacto es Blacephalon.<|im_end|>
----------------------------------------------------------------------

10. Pregunta: ¿Firazyr es un Pokémon o medicamento? - (Nombre de medicamento;icatibant;para ataques agudos de angioedema hereditario)

Firazyr no es un Pokémon registrado en la base de datos de Pokémon. Es posible que haya sido un error en la búsqueda o que se refiera a un medicamento. En ese caso, probablemente corresponda a otra cosa, como un tratamiento o sustancia química.<|im_end|>
```