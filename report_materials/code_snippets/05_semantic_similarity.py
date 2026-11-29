    torch.set_num_threads(8)
    model, scheme_vectors, routine_vectors = _semantic_model(schemes)
    batch_size = int(schemes.get("batch_size", 64))
    total = len(pending)
    for start in range(0, total, batch_size):
        chunk = pending[start : start + batch_size]
        vectors = model.encode(
            [text for _, text, _ in chunk],
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        scheme_sim = np.max(vectors @ scheme_vectors.T, axis=1)
        routine_sim = np.max(vectors @ routine_vectors.T, axis=1)
        scores = np.maximum(0, scheme_sim - routine_sim)
        for (message_id, _, digest), score in zip(chunk, scores):
            cache[message_id] = (digest, float(score))
