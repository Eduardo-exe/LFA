"""Algoritmo de transformação AFN -> AFD (Construção de Subconjuntos) e simulação."""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass
from typing import Any

MAX_STATES = 4
MAX_TRANSITIONS = 8
MAX_ALPHABET = 3

EPSILON_SYMBOLS = {"ε", "λ"}


@dataclass(frozen=True)
class Transition:
    origin: str
    symbol: str
    target: str


def _natural_sort_key(value: str) -> tuple[int, Any]:
    """Ordena números numericamente antes de strings lexicográficas."""
    if value.isdigit():
        return (0, int(value))
    return (1, value)


def format_subset(subset: frozenset[str]) -> str:
    """Formata um subconjunto de estados, ex: {0, 2, 3} ou ∅."""
    if not subset:
        return "∅"
    ordered = sorted(subset, key=_natural_sort_key)
    return "{" + ", ".join(ordered) + "}"


def parse_state_list(raw: str) -> list[str]:
    """Extrai lista de estados preservando ordem e removendo duplicatas."""
    if not raw or not raw.strip():
        return []
    tokens = [t.strip() for t in re.split(r"[\s,;]+", raw.strip()) if t.strip()]
    seen: set[str] = set()
    result: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            result.append(tok)
    return result


def parse_transition_line(line: str, states: list[str]) -> Transition:
    """Interpreta uma linha da função programa.

    Aceita formatos como:
      - Compacto (PDF): 0a2, q0aq1
      - Com separadores: 0 a 2 | 0, a, 2 | 0 -> a -> 2 | (0, a) -> 2
    """
    cleaned = line.strip()
    if not cleaned:
        raise ValueError("Linha de transição vazia.")

    # Tenta primeiro formatos com separadores explícitos (espaço, vírgula, ->, =>, ;)
    normalized = re.sub(r"[()]", " ", cleaned)
    normalized = re.sub(r"->|=>|[,;]", " ", normalized)
    parts = [p for p in normalized.split() if p]
    if len(parts) == 3:
        return Transition(origin=parts[0], symbol=parts[1], target=parts[2])

    # Formato compacto sem separadores, ex: 0a2 ou q0aq1
    if len(parts) == 1:
        token = parts[0]
        # Ordena estados do maior para o menor para evitar match parcial errado
        sorted_states = sorted(states, key=len, reverse=True)
        matches: list[Transition] = []
        for origin in sorted_states:
            if not token.startswith(origin):
                continue
            rest = token[len(origin) :]
            for target in sorted_states:
                if len(rest) > len(target) and rest.endswith(target):
                    symbol = rest[: len(rest) - len(target)]
                    if symbol:
                        matches.append(Transition(origin=origin, symbol=symbol, target=target))

        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            # Prefere símbolo de 1 caractere se houver ambiguidade
            single_char = [m for m in matches if len(m.symbol) == 1]
            if len(single_char) == 1:
                return single_char[0]
            raise ValueError(
                f"Transição '{cleaned}' é ambígua para os estados informados. "
                "Use espaços ou vírgulas (ex: 'q0 a q1')."
            )

    raise ValueError(
        f"Não foi possível interpretar a transição '{cleaned}'. "
        "Use o formato compacto '0a2' ou separado '0, a, 2'."
    )


def parse_transitions(raw: str, states: list[str]) -> list[Transition]:
    """Interpreta múltiplas linhas da função programa."""
    transitions: list[Transition] = []
    for idx, line in enumerate(raw.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            transitions.append(parse_transition_line(line, states))
        except ValueError as exc:
            raise ValueError(f"Linha {idx}: {exc}") from exc
    return transitions


def _epsilon_closure(
    state_set: set[str] | frozenset[str],
    adj: dict[tuple[str, str], set[str]],
    eps_symbols: set[str],
) -> frozenset[str]:
    """Calcula o fecho-ε (epsilon-closure) de um conjunto de estados."""
    closure = set(state_set)
    stack = list(state_set)
    while stack:
        curr = stack.pop()
        for eps in eps_symbols:
            for nxt in adj.get((curr, eps), set()):
                if nxt not in closure:
                    closure.add(nxt)
                    stack.append(nxt)
    return frozenset(closure)


def convert_afn_to_afd(
    states_raw: str,
    initial_raw: str,
    transitions_raw: str,
    finals_raw: str,
    *,
    enforce_limits: bool = True,
    include_dead_state: bool = False,
    ampersand_as_epsilon: bool = False,
) -> dict[str, Any]:
    """Executa a transformação AFN -> AFD usando Construção de Subconjuntos."""
    states = parse_state_list(states_raw)
    if not states:
        raise ValueError("Informe pelo menos 1 estado para o autômato.")

    if enforce_limits and len(states) > MAX_STATES:
        raise ValueError(
            f"Restrição violada: o AFN pode ter no máximo {MAX_STATES} estados "
            f"(foram informados {len(states)})."
        )

    initial_list = parse_state_list(initial_raw)
    if len(initial_list) != 1:
        raise ValueError("Informe exatamente 1 estado inicial.")
    initial_state = initial_list[0]
    if initial_state not in states:
        raise ValueError(
            f"O estado inicial '{initial_state}' não pertence aos estados informados ({', '.join(states)})."
        )

    finals = parse_state_list(finals_raw)
    for f in finals:
        if f not in states:
            raise ValueError(
                f"O estado final '{f}' não pertence aos estados informados ({', '.join(states)})."
            )

    transitions = parse_transitions(transitions_raw, states)
    if enforce_limits and len(transitions) > MAX_TRANSITIONS:
        raise ValueError(
            f"Restrição violada: o AFN pode ter no máximo {MAX_TRANSITIONS} transições "
            f"(foram informadas {len(transitions)})."
        )

    eps_symbols = set(EPSILON_SYMBOLS)
    if ampersand_as_epsilon:
        eps_symbols.add("&")

    adj: dict[tuple[str, str], set[str]] = {}
    alphabet_set: set[str] = set()
    for t in transitions:
        if t.origin not in states:
            raise ValueError(f"Estado de origem '{t.origin}' na transição '{t.origin}{t.symbol}{t.target}' não existe.")
        if t.target not in states:
            raise ValueError(f"Estado de destino '{t.target}' na transição '{t.origin}{t.symbol}{t.target}' não existe.")
        adj.setdefault((t.origin, t.symbol), set()).add(t.target)
        if t.symbol not in eps_symbols:
            alphabet_set.add(t.symbol)

    alphabet = sorted(alphabet_set, key=_natural_sort_key)
    if enforce_limits and len(alphabet) > MAX_ALPHABET:
        raise ValueError(
            f"Restrição violada: o alfabeto pode ter no máximo {MAX_ALPHABET} símbolos "
            f"(foram encontrados {len(alphabet)}: {', '.join(alphabet)})."
        )

    # Construção de Subconjuntos (Subset Construction)
    final_set = set(finals)
    start_subset = _epsilon_closure({initial_state}, adj, eps_symbols)

    subset_to_id: dict[frozenset[str], str] = {}
    queue: deque[frozenset[str]] = deque()
    steps: list[str] = []

    def get_or_create_id(subset: frozenset[str]) -> str:
        if subset not in subset_to_id:
            idx = len(subset_to_id)
            subset_to_id[subset] = f"D{idx}"
        return subset_to_id[subset]

    start_id = get_or_create_id(start_subset)
    queue.append(start_subset)

    if start_subset == frozenset({initial_state}):
        steps.append(f"Estado inicial do AFD: {start_id} = {format_subset(start_subset)}")
    else:
        steps.append(
            f"Estado inicial do AFD (com fecho-ε de {initial_state}): "
            f"{start_id} = {format_subset(start_subset)}"
        )

    afd_transitions: list[dict[str, str]] = []
    transition_table: dict[str, dict[str, str | None]] = {}
    visited: set[frozenset[str]] = set()

    while queue:
        curr_subset = queue.popleft()
        if curr_subset in visited:
            continue
        visited.add(curr_subset)
        curr_id = subset_to_id[curr_subset]
        transition_table[curr_id] = {}

        if not curr_subset:
            # Estado de erro / morto (∅)
            for sym in alphabet:
                transition_table[curr_id][sym] = curr_id
                afd_transitions.append({"from": curr_id, "symbol": sym, "to": curr_id})
            steps.append(f"Processando {curr_id} = ∅: todas as transições permanecem em ∅.")
            continue

        for sym in alphabet:
            move_result: set[str] = set()
            for q in curr_subset:
                move_result.update(adj.get((q, sym), set()))

            target_subset = _epsilon_closure(move_result, adj, eps_symbols) if move_result else frozenset()

            if not target_subset and not include_dead_state:
                transition_table[curr_id][sym] = None
                steps.append(
                    f"δ({format_subset(curr_subset)}, '{sym}') = ∅ (sem transição)"
                )
                continue

            is_new = target_subset not in subset_to_id
            target_id = get_or_create_id(target_subset)
            transition_table[curr_id][sym] = target_id
            afd_transitions.append({"from": curr_id, "symbol": sym, "to": target_id})

            tag = " [novo estado]" if is_new else ""
            steps.append(
                f"δ({format_subset(curr_subset)}, '{sym}') = {format_subset(target_subset)} ({target_id}){tag}"
            )
            if target_subset not in visited:
                queue.append(target_subset)

    afd_states = []
    afd_finals = []
    for subset, state_id in subset_to_id.items():
        is_init = subset == start_subset
        is_fin = bool(subset & final_set)
        is_dead = len(subset) == 0
        label = format_subset(subset)
        if is_fin:
            afd_finals.append(state_id)
        afd_states.append(
            {
                "id": state_id,
                "label": label,
                "subset": sorted(subset, key=_natural_sort_key),
                "is_initial": is_init,
                "is_final": is_fin,
                "is_dead": is_dead,
            }
        )

    return {
        "afn": {
            "states": [
                {
                    "id": s,
                    "label": s,
                    "is_initial": s == initial_state,
                    "is_final": s in final_set,
                }
                for s in states
            ],
            "alphabet": alphabet,
            "initial": initial_state,
            "finals": finals,
            "transitions": [
                {"from": t.origin, "symbol": t.symbol, "to": t.target} for t in transitions
            ],
            "uses_epsilon": any(t.symbol in eps_symbols for t in transitions),
        },
        "afd": {
            "states": afd_states,
            "alphabet": alphabet,
            "initial": start_id,
            "finals": afd_finals,
            "transitions": afd_transitions,
            "transition_table": transition_table,
        },
        "steps": steps,
    }


def simulate_word(
    conversion_result: dict[str, Any],
    word: str,
    *,
    ampersand_as_epsilon: bool = False,
) -> dict[str, Any]:
    """Simula uma palavra tanto no AFN quanto no AFD resultante."""
    afn = conversion_result["afn"]
    afd = conversion_result["afd"]
    alphabet = set(afn["alphabet"])

    eps_symbols = set(EPSILON_SYMBOLS)
    if ampersand_as_epsilon:
        eps_symbols.add("&")

    # Trata "ε" ou "λ" digitados como palavra vazia
    clean_word = "" if word in ("ε", "λ") else word

    for ch in clean_word:
        if ch not in alphabet:
            raise ValueError(
                f"O símbolo '{ch}' não pertence ao alfabeto ({', '.join(afn['alphabet']) or 'vazio'})."
            )

    # 1) Simulação no AFN
    afn_adj: dict[tuple[str, str], set[str]] = {}
    for t in afn["transitions"]:
        afn_adj.setdefault((t["from"], t["symbol"]), set()).add(t["to"])
    afn_finals = set(afn["finals"])

    afn_current = _epsilon_closure({afn["initial"]}, afn_adj, eps_symbols)
    afn_trace: list[dict[str, Any]] = [
        {"step": 0, "symbol": "início", "states": sorted(afn_current, key=_natural_sort_key)}
    ]
    for idx, ch in enumerate(clean_word, start=1):
        next_states: set[str] = set()
        for q in afn_current:
            next_states.update(afn_adj.get((q, ch), set()))
        afn_current = _epsilon_closure(next_states, afn_adj, eps_symbols) if next_states else frozenset()
        afn_trace.append(
            {"step": idx, "symbol": ch, "states": sorted(afn_current, key=_natural_sort_key)}
        )
    afn_accepted = bool(afn_current & afn_finals)

    # 2) Simulação no AFD
    afd_table: dict[str, dict[str, str | None]] = afd["transition_table"]
    afd_finals = set(afd["finals"])
    state_labels = {s["id"]: s["label"] for s in afd["states"]}

    afd_current: str | None = afd["initial"]
    afd_trace: list[dict[str, Any]] = [
        {
            "step": 0,
            "symbol": "início",
            "state": afd_current,
            "label": state_labels.get(afd_current, "∅") if afd_current else "∅",
        }
    ]
    for idx, ch in enumerate(clean_word, start=1):
        if afd_current is not None:
            afd_current = afd_table.get(afd_current, {}).get(ch)
        afd_trace.append(
            {
                "step": idx,
                "symbol": ch,
                "state": afd_current,
                "label": state_labels.get(afd_current, "∅") if afd_current else "∅",
            }
        )
    afd_accepted = afd_current is not None and afd_current in afd_finals

    return {
        "word": clean_word if clean_word else "ε (vazia)",
        "afn": {"accepted": afn_accepted, "trace": afn_trace},
        "afd": {"accepted": afd_accepted, "trace": afd_trace},
        "equivalent": afn_accepted == afd_accepted,
    }
