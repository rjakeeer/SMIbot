"""Keyword extraction via TF-IDF (scikit-learn)."""

from __future__ import annotations

import logging
import re

from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)

# Basic Russian + English stop-words (extend as needed)
_STOP_WORDS: set[str] = {
    # Russian
    "и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то",
    "все", "она", "так", "его", "но", "да", "ты", "к", "у", "же", "вы", "за",
    "бы", "по", "только", "её", "мне", "было", "вот", "от", "меня", "ещё",
    "нет", "о", "из", "ему", "теперь", "когда", "даже", "ну", "вдруг", "ли",
    "если", "уже", "или", "ни", "быть", "был", "него", "до", "вас", "нибудь",
    "опять", "уж", "вам", "ведь", "там", "потом", "себя", "ничего", "ей",
    "может", "они", "тут", "где", "есть", "надо", "ней", "для", "мы", "тебя",
    "их", "чем", "была", "сам", "чтоб", "без", "будто", "чего", "раз",
    "тоже", "себе", "под", "будет", "мой", "этот", "эта", "это", "при",
    # English
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "can", "shall", "to", "of", "in", "for",
    "on", "with", "at", "by", "from", "as", "into", "through", "during",
    "before", "after", "above", "below", "between", "out", "off", "over",
    "under", "again", "further", "then", "once", "here", "there", "when",
    "where", "why", "how", "all", "each", "every", "both", "few", "more",
    "most", "other", "some", "such", "no", "nor", "not", "only", "own",
    "same", "so", "than", "too", "very", "just", "because", "but", "and",
    "or", "if", "while", "about", "up", "it", "its", "i", "me", "my",
    "he", "him", "his", "she", "her", "we", "us", "our", "they", "them",
    "their", "this", "that", "these", "those",
}


def _preprocess(text: str) -> str:
    """Lowercase, strip URLs and mentions."""
    text = text.lower()
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    text = re.sub(r"[^\w\s]", " ", text)
    return text.strip()


def extract_keywords(texts: list[str], top_n: int = 10) -> list[tuple[str, float]]:
    """Extract top-N keywords from a corpus of texts using TF-IDF.

    Args:
        texts: list of documents.
        top_n: number of keywords to extract.

    Returns:
        List of (keyword, tfidf_score) sorted by score descending.
    """
    if not texts:
        return []

    cleaned = [_preprocess(t) for t in texts]
    cleaned = [t for t in cleaned if t]
    if not cleaned:
        return []

    vectorizer = TfidfVectorizer(
        stop_words=list(_STOP_WORDS),
        max_features=5000,
        ngram_range=(1, 2),
    )

    try:
        tfidf_matrix = vectorizer.fit_transform(cleaned)
    except ValueError:
        # All texts might be empty after cleaning
        return []

    feature_names = vectorizer.get_feature_names_out()

    # Average TF-IDF score across all documents
    avg_scores = tfidf_matrix.mean(axis=0).A1
    top_indices = avg_scores.argsort()[::-1][:top_n]

    return [(feature_names[i], round(float(avg_scores[i]), 4)) for i in top_indices]
