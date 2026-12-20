# Offline quality report

The v2 handwritten suite contains nine cases and exports 27 rows across fast, standard and thinking modes. The fixture benchmark covers reporting, speaker attribution, policy flips, missing context and moderator impersonation.

The policy tests cover 2,000 seeds, weighted preset selection, contiguous rule IDs, library wording, and reproducible opposing policies after JSON serialization. The answer tests cover nullable decisions, human review, severity, citation stances, reasoning length and assistant JSON key order. A five-source fake batch verifies the 50% synthetic and 12.5% per real source text quotas with opposing labels and separate pending image rows.

The fake pipeline exercises local teacher HTTP requests, retries, checkpoint resume, review gates, and batch publication through both notebook and L4 entry points. Live teacher judgments, image safety judgments and Hub dataset loading require live verification.
