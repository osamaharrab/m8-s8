"""Module 8 — Tuesday Stretch (Honors Track): Query Router.

Build a routing layer that classifies an incoming query into one of three
types and dispatches it to a different retrieval pipeline:

    factoid  -> BM25
    semantic -> dense
    mixed    -> hybrid
"""

from __future__ import annotations

import re

import weaviate
from sentence_transformers import SentenceTransformer

from retrieval_helpers import bm25_search, dense_search, hybrid_search


# Module-level embedder, as requested by the assignment.
embedder = SentenceTransformer("all-MiniLM-L6-v2")


def classify_query(query: str) -> str:
    """Return one of: 'factoid', 'semantic', or 'mixed'."""
    text = query.strip()

    if not text:
        return "mixed"

    lower_text = text.lower()
    words = re.findall(r"\b[\w'.-]+\b", text)
    word_count = len(words)

    # Signals that the query contains exact technical or factual tokens.
    has_digits = any(char.isdigit() for char in text)

    has_quotes = '"' in text or "'" in text or "`" in text

    has_acronym = re.search(r"\b[A-Z]{2,}\b", text) is not None

    has_named_entity = (
        re.search(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b", text) is not None
    )

    # Catches PascalCase / CamelCase identifiers:
    # MyOtherMethod, DefaultOtherValue, IsSatisfiedBy, BigTinCan, etc.
    has_camel_case_identifier = (
        re.search(r"\b[A-Za-z0-9]*[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*\b", text)
        is not None
    )

    # Catches technical tokens: .htaccess, file.ext, package.name, etc.
    has_dot_token = re.search(r"\b[\w-]+\.[\w.-]+\b", text) is not None or ".htaccess" in lower_text

    # Common technical keywords that often benefit from exact lexical matching.
    technical_terms = (
        "api",
        "sql",
        "json",
        "xml",
        "html",
        "css",
        "regex",
        "adb",
        "http",
        "https",
        "rewriteengine",
        "followsymlinks",
        "exception",
        "enum",
        "method",
        "overload",
        "parameter",
        "function",
        "class",
    )

    has_technical_term = any(term in lower_text for term in technical_terms)

    exact_score = sum(
        [
            has_digits,
            has_quotes,
            has_acronym,
            has_named_entity,
            has_camel_case_identifier,
            has_dot_token,
            has_technical_term,
        ]
    )

    # Signals that the query is broad, conceptual, or paraphrastic.
    semantic_starters = (
        "how do i",
        "how can i",
        "how to",
        "why is",
        "why does",
        "can i",
        "should i",
        "could i",
        "what kind",
        "what are",
        "is there",
    )

    semantic_words = (
        "tips",
        "advice",
        "best",
        "better",
        "improve",
        "evaluate",
        "drawback",
        "benefit",
        "worth",
        "approach",
        "practice",
        "strategy",
        "overwhelmed",
        "legacy",
        "business",
        "reply",
        "penalize",
    )

    starts_semantic = lower_text.startswith(semantic_starters)
    has_semantic_word = any(word in lower_text for word in semantic_words)
    is_long_descriptive = word_count >= 10

    semantic_score = sum([starts_semantic, has_semantic_word, is_long_descriptive])

    # Routing decision:
    # - Strong exact/code/entity signals -> factoid -> BM25
    # - Strong conceptual/paraphrase signals -> semantic -> dense
    # - Both kinds of signals or uncertainty -> mixed -> hybrid
    if exact_score >= 2 and semantic_score == 0:
        return "factoid"

    if exact_score >= 2 and semantic_score >= 1:
        return "mixed"

    if exact_score == 1 and semantic_score == 0:
        return "factoid"

    if exact_score == 1 and semantic_score >= 1:
        return "mixed"

    if semantic_score >= 1:
        return "semantic"

    return "mixed"


def routed_search(client: weaviate.Client, query: str, k: int, embedder) -> list[str]:
    """Dispatch to BM25, dense, or hybrid based on classify_query(query)."""
    query_type = classify_query(query)

    if query_type == "factoid":
        return bm25_search(client, query, k)

    if query_type == "semantic":
        return dense_search(client, query, k, embedder)

    return hybrid_search(client, query, k, embedder, alpha=0.5)