from transformers import AutoModelForCausalLM, AutoTokenizer, TextStreamer
import torch

model_id = "LiquidAI/LFM2.5-1.2B-Instruct"

tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(
    model_id,
    device_map="auto",       # usa tu GPU automáticamente
    dtype=torch.bfloat16,    # liviano, ideal para 12GB
)

preguntas = [
    ["¿Cresselia es un Pokémon o medicamento?","Pokémon 488;Cresselia;Legendario,Levitación;Sus alas semejantes a un velo"],
    ["¿Celexa es un Pokémon o medicamento?","Nombre de medicamento citalopram, antidepresivo"],
    ["¿Clasteon es un Pokémon o medicamento?","Nombre de medicamento ácido clodrónico;frenar la destrucción del tejido óseo"],
    ["¿Nincada es un Pokémon o medicamento?","Pokémon 290;Nincada;tipo Bicho y Tierra"],
    ["¿Arctozolt es un Pokémon o medicamento?","Pokémon 881;Arctozolt;tipo Eléctrico y Hielo"],
    ["¿Basculin es un Pokémon o medicamento?","Pokémon 550;Basculin;tipo Agua"],
    ["¿Geodon es un Pokémon o medicamento?","Nombre de medicamento;ziprasidona,medicamento antipsicótico"],
    ["¿Calyrex es un Pokémon o medicamento?","Pokémon 898;Calyrex;tipo Psíquico / Planta"],
    ["¿Blacephalon es un Pokémon o medicamento?","Pokémon 806;Blacephalon;tipo Fuego y Fantasma"],
    ["¿Firazyr es un Pokémon o medicamento?","Nombre de medicamento;icatibant;para ataques agudos de angioedema hereditario"]
]

for i, pregunta in enumerate(preguntas, 1):
    print("-" * 70)
    print(f"\n{i}. Pregunta: {pregunta[0]} - ({pregunta[1]})\n")
    # formato de chat (ChatML-like)
    messages = [
        {"role": "user", "content": pregunta[0]}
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