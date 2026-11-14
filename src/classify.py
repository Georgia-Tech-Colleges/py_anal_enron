"""Logistic regression on TF-IDF. Trains only when a human label file exists."""


def fit_classifier(texts, labels):
    """Fit on labeled texts. Return the vectorizer, the model, and CV metrics.

    Metrics are None when there are fewer than 20 labels or only one class.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import precision_recall_fscore_support
    from sklearn.model_selection import cross_val_predict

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
    return vectorizer, model, metrics


def predict_proba(vectorizer, model, texts):
    features = vectorizer.transform(texts)
    # Column 1 is the probability of label 1.
    return model.predict_proba(features)[:, 1]
