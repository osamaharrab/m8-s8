# Query Router Report

## Classifier Accuracy

I implemented a rule-based query router. The classifier uses simple lexical signals to decide whether a query is `factoid`, `semantic`, or `mixed`. Queries with exact technical identifiers, acronyms, digits, quoted text, CamelCase names, dot-files, or configuration tokens are routed toward `factoid`. Broad advice questions, conceptual questions, and paraphrastic queries are routed toward `semantic`. Ambiguous queries are routed to `mixed`.

Using the lab query labels as a strict proxy, where `factoid` maps to `factoid` and `paraphrastic` maps to `semantic`, the classifier accuracy was:

| Query Type | Accuracy |
|---|---:|
| Factoid | 0.100 |
| Paraphrastic | 0.367 |
| Overall | 0.233 |

This strict score is low because the router often uses the `mixed` class for uncertain queries, while the lab labels only contain `factoid` and `paraphrastic`. In other words, some “incorrect” classifier decisions still route to hybrid retrieval, which can be a reasonable fallback.

## End-to-End Retrieval Results

| Retriever | recall@5 | recall@10 | MRR |
|---|---:|---:|---:|
| BM25 | 0.567 | 0.633 | 0.547 |
| Dense | 0.900 | 0.933 | 0.670 |
| Hybrid alpha=0.5 | 0.867 | 0.983 | 0.692 |
| Routed Retriever | 0.800 | 0.950 | 0.689 |

The routed retriever beat BM25 by a large margin on all aggregate metrics. It also came close to hybrid retrieval on MRR, with routed MRR at 0.689 compared to hybrid MRR at 0.692. However, it did not beat the best single retriever overall. Dense retrieval had better recall@5, and hybrid retrieval had better recall@10 and slightly better MRR.

## When Routing Helps and When It Loses

Routing helps when the query contains strong exact-match technical signals. For example, a query like “What is the FollowSymLinks RewriteEngine .htaccess pattern for redirecting yoursite.com?” contains distinctive tokens such as `FollowSymLinks`, `RewriteEngine`, and `.htaccess`. These are ideal BM25 signals because exact lexical matching is more reliable than semantic similarity for rare configuration terms.

Routing also helps conceptually on broad paraphrastic questions such as “What kind of programming languages have the highest pedagogical value?” or “How can I sell a legacy program rewrite to the business?” These are meaning-based questions, so dense retrieval is the better default because the relevant post may use different surface wording.

The router loses when the rule-based classifier chooses the wrong route or is too conservative. In this run, many queries were sent to `mixed`, which means hybrid retrieval was used even when pure dense retrieval would have ranked the gold document higher. This explains why routed recall@5 was lower than dense recall@5. The main lesson is that routing is only useful if the classifier is reliable. A weak router can underperform the best single retriever, even when each individual retriever works well. For this corpus, hybrid retrieval remains the safest default, while routing is promising but needs a better classifier or a tuned rule set.