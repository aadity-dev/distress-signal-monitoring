# Qualitative & Quantitative ML Error Analysis

## 1. Error Taxonomy & Directionality

A stratified review of classification errors across E1 and E2 identified six primary error mechanisms:

1. **Depression vs. Suicidal Ideation Conflation:** Texts expressing severe despair ("I have no reason to stay here") frequently trigger classifier confusion between `Depressed` and `Suicidal` due to overlapping vocabulary.
2. **Contextual Negation:** Naive lexical matches struggle with complex negations ("I am not saying I want to die, just exhausted"). M2 mitigates this via n-gram contexts, but edge cases persist.
3. **Short / Low-Context Snippets:** Messages containing fewer than 5 words exhibit high variance and often fall into the majority class (`Others`).
4. **Social Media Stylistic Shift:** Dataset B exhibits distinct colloquial punctuation and emoji usage compared to Dataset A, accounting for part of the cross-dataset generalization gap.
5. **Multiple Emotional Themes:** Texts presenting simultaneous frustration and anxiety ("So angry at myself for panicking") represent ambiguous multi-label boundaries in a strict single-label setup.
6. **Benchmark Label Inconsistencies:** External annotations contain noise where nearly identical statements carry differing labels across datasets.

## 2. Privacy-Safe Error Documentation

In adherence to Section 8.9 of the project plan, no verbatim sensitive posts from external datasets are reproduced in public documentation. Paraphrased descriptions and aggregated metrics are used exclusively.
