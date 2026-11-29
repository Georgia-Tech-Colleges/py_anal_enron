    weights = defaultdict(int)
    for sender, recipient, n in rows:
        if not recipient or sender == recipient:
            continue
        if sender not in expansion and recipient not in expansion:
            continue
        weights[tuple(sorted((sender, recipient)))] += n

    graph = nx.Graph()
    for (a, b), n in weights.items():
        graph.add_edge(a, b, weight=n)

    found = {}
    for seed in sorted(expansion):
        if seed not in graph:
            continue
        for other, attr in graph[seed].items():
            weight = attr["weight"]
            if weight < min_messages or other in blocked:
                continue
            if _excluded(other, patterns):
                continue
            if weight > found.get(other, (0, ""))[0]:
                found[other] = (weight, seed)
    return [(addr, weight, seed) for addr, (weight, seed) in found.items()]
