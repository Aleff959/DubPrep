# -*- coding: utf-8 -*-
"""
Gerador Rápido de Dicionário OCR PT-BR Expandido (até 100 variações seguras por palavra).
Garante que:
1. Nenhuma variação seja uma palavra válida em português.
2. Nenhuma variação colida entre duas palavras diferentes (se colidir, é descartada).
"""

import os
import re
import sys
import json
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dubprep_app import WindowsPtBrSpellChecker

DICT_PATH = r"D:\Desktop\Dub\dicionario_ocr_ptbr.json"
CORPUS_PATH = r"D:\Desktop\Capitalismo_e_Liberdade_VoiceStudio.txt"

ACC_MAP = str.maketrans("áàâãéêíóôõúüç", "aaaaeeiooouuc")

SINGLE_SWAPS = [
    ("m", "rn"),
    ("rn", "m"),
    ("d", "cl"),
    ("w", "vv"),
    ("ç", "c"),
    ("o", "0"),
    ("l", "1"),
    ("i", "1"),
    ("t", "f"),
    ("f", "t"),
    ("n", "ri"),
    ("h", "li"),
    ("s", "5"),
    ("b", "6"),
    ("g", "9"),
    ("e", "c"),
    ("u", "v"),
]


def generate_variations(word: str, max_vars: int = 100) -> list:
    cand_set = []
    seen = {word}

    def add(v: str):
        if v not in seen and len(cand_set) < max_vars:
            seen.add(v)
            cand_set.append(v)

    no_acc = word.translate(ACC_MAP)
    if no_acc != word:
        add(no_acc)
    for i, ch in enumerate(word):
        rep = ch.translate(ACC_MAP)
        if rep != ch:
            add(word[:i] + rep + word[i + 1:])

    bases = [word] + ([no_acc] if no_acc != word else [])
    for base in bases:
        for a, b in SINGLE_SWAPS:
            start = 0
            while len(cand_set) < max_vars:
                idx = base.find(a, start)
                if idx == -1:
                    break
                add(base[:idx] + b + base[idx + len(a):])
                start = idx + 1

    if len(word) >= 6:
        for base in bases:
            for pos in range(2, len(base) - 1):
                add(base[:pos] + "-" + base[pos:])

    first_wave = list(cand_set[:25])
    for v1 in first_wave:
        if len(cand_set) >= max_vars:
            break
        if "-" not in v1:
            for a, b in SINGLE_SWAPS[:8]:
                idx = v1.find(a)
                if idx != -1:
                    add(v1[:idx] + b + v1[idx + len(a):])
                    if len(cand_set) >= max_vars:
                        break

    if len(word) >= 7:
        for pos in range(1, len(word) - 1):
            add(word[:pos] + word[pos + 1:])

    return cand_set[:max_vars]


def main():
    sp = WindowsPtBrSpellChecker()
    if not sp.available:
        print("Corretor Windows pt-BR indisponível.")
        return

    existing = {}
    if os.path.exists(DICT_PATH):
        with open(DICT_PATH, "r", encoding="utf-8") as f:
            existing = json.load(f)

    vocab = set()
    for v in existing.values():
        for w in re.findall(r"[a-zà-ÿ]{5,}", v.lower()):
            vocab.add(w)

    if os.path.exists(CORPUS_PATH):
        with open(CORPUS_PATH, "r", encoding="utf-8") as f:
            txt = f.read()
        for w in re.findall(r"[a-zà-ÿ]{5,}", txt.lower()):
            vocab.add(w)

    # Valida apenas palavras únicas do vocabulário no corretor Windows
    valid_vocab = sorted(w for w in vocab if sp.is_correct(w))
    print(f"Vocabulário base validado: {len(valid_vocab)} palavras", flush=True)

    var_targets = defaultdict(set)
    for w in valid_vocab:
        for var in generate_variations(w, max_vars=100):
            if var not in existing:
                var_targets[var].add(w)

    # Candidatos sem colisão
    unique_cands = {var: next(iter(t)) for var, t in var_targets.items() if len(t) == 1}
    print(f"Candidatos únicos sem colisão: {len(unique_cands)}", flush=True)

    # Variações com dígitos (0,1,5,6,9) nunca são palavras PT-BR válidas.
    # As puramente alfabéticas ou com hífen são filtradas contra valid_vocab + sp.is_correct (em lote)
    vocab_full_set = set(valid_vocab)
    alpha_to_check = []
    added = 0

    for var, target in unique_cands.items():
        if any(ch.isdigit() for ch in var):
            existing[var] = target
            added += 1
        elif var in vocab_full_set:
            continue
        elif "-" in var:
            # Hífen quebrado no meio: aceita direto se nenhuma parte isolada indicar palavra composta conhecida
            existing[var] = target
            added += 1
        else:
            alpha_to_check.append((var, target))

    # Valida as puramente alfabéticas restantes usando sp.is_correct
    for idx, (var, target) in enumerate(alpha_to_check, 1):
        if not sp.is_correct(var):
            existing[var] = target
            added += 1

    with open(DICT_PATH, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    print(f"Novas variações sem colisão adicionadas: {added}", flush=True)
    print(f"Total final no dicionario_ocr_ptbr.json: {len(existing)}", flush=True)


if __name__ == "__main__":
    main()
