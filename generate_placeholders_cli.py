# generate_placeholders_cli.py

def generate_statistical_placeholders(hombro="ambos"):
    placeholders = set()

    suffixes = []
    if hombro == "hi":
        suffixes = ["_l"]
    elif hombro == "hd":
        suffixes = ["_d"]
    elif hombro == "ambos":
        suffixes = ["_l", "_d"]
    else:
        raise ValueError(f"Invalid hombro value: {hombro}")

    movimientos = {
        "flex": "flex",
        "ext": "ext",
        "abd": "abd",
        "adu": "adu",
        "rot_ext": "rot_ext",
        "rot_int": "rot_int"
    }

    sets = ["p1", "p2", "p3"]
    for mov_key, mov in movimientos.items():
        for sfx in suffixes:
            for set_id in sets:
                placeholders.add(f"{{{{{mov_key}_max_{set_id}{sfx}}}}}")
                placeholders.add(f"{{{{rango_{mov}_{set_id}{sfx}}}}}")
                placeholders.add(f"{{{{freq_{mov}_{set_id}{sfx}}}}}")
                placeholders.add(f"{{{{tiem_{mov}_{set_id}{sfx}}}}}")

            # Promedios
            placeholders.add(f"{{{{{mov_key}_max_promedio{sfx}}}}}")
            placeholders.add(f"{{{{{mov_key}_min_promedio{sfx}}}}}")
            placeholders.add(f"{{{{rango_{mov}_promedio{sfx}}}}}")
            placeholders.add(f"{{{{freq_{mov}_promedio{sfx}}}}}")
            placeholders.add(f"{{{{tiem_{mov}_promedio{sfx}}}}}")

    return sorted(list(placeholders))


if __name__ == "__main__":
    print("🔍 Generating placeholder keys for 'ambos' (both shoulders)...")
    keys = generate_statistical_placeholders("ambos")

    print(f"\n🧾 Total placeholders: {len(keys)}\n")
    for key in keys:
        print(key)

    with open("generated_placeholders.txt", "w", encoding="utf-8") as f:
        for key in keys:
            f.write(key + "\n")

    print("\n✅ Output written to 'generated_placeholders.txt'")
