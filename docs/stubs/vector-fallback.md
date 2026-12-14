# TODO: vector fallback

Not implemented.

When no spec matches every structured filter, results should come from embedding search over the spec text. Rank is similarity times an adoption score, and the card is labeled approximate. Adoption (downloads, forks, conformance passes, issue rate) is not collected yet, and this build does not write embeddings.

The starter has no approximate results. A miss stays a miss, with a note that this fallback is still a TODO.
