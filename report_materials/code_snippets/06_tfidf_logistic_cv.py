    vectorizer = TfidfVectorizer(max_features=20000, ngram_range=(1, 2), min_df=1)
    features = vectorizer.fit_transform(texts)
    model = LogisticRegression(class_weight="balanced", max_iter=400)
    metrics = None
    classes = set(labels)
    if len(classes) == 2 and len(labels) >= 20:
        folds = 5 if len(labels) >= 30 else 2
        predicted = cross_val_predict(model, features, labels, cv=folds)
        precision, recall, f1, _ = precision_recall_fscore_support(
            labels, predicted, average="binary", zero_division=0
        )
        metrics = {
            "precision": float(precision),
            "recall": float(recall),
            "f1": float(f1),
            "folds": folds,
            "n": len(labels),
        }
    model.fit(features, labels)
