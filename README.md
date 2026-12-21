# Grounded or Not

A small deterministic checker for whether claims in an AI answer are supported by a reference policy. It uses only the Python standard library: no API keys, external services, model downloads, or secrets.

The intended minimum Python version is **Python 3.11**.

## Run it

From the repository root:

```text
python -m grounded_or_not demo
python -m grounded_or_not check --reference examples/reference.txt --answer examples/answer.txt
python -m unittest discover -s tests -v
```

## Python usage

```python
from grounded_or_not import check_answer

result = check_answer(
    "Customers may return unopened items within 30 days.",
    "Customers may return unopened items within 30 days.",
)

print(result.claims[0].verdict)  # supported
```

## Algorithm

The checker splits reference text into sentences. It splits answer sentences conservatively: semicolons split, but `and`, `but`, and `while` split only when both sides look like independent factual clauses. This avoids splitting object lists such as “refunds and exchanges”.

For each claim:

1. An exact-match path compares lower-cased text with normalized whitespace and only harmless sentence-ending punctuation removed. It retains currency signs, percentage symbols, negation, modals, numbers, and conditions.
2. Otherwise, overlapping meaningful words locate candidate reference sentences. A small morphology/synonym normalizer helps with ordinary paraphrases, but the manually listed action words are only an alignment heuristic.
3. Candidate evidence is checked for numbers, negation, permission versus obligation (`may` versus `must`), temporal/directional markers (`before` versus `after`, `above` versus `below`), and condition markers.
4. Support requires complete coverage of the claim's normalized meaningful terms plus agreement on those markers. This rejects high-overlap additions such as “online instantly” when “instantly” is absent from the reference.

The checker considers more than the highest-overlap candidate when looking for supporting or conflicting evidence. Text overlap and token-set coverage are evidence-selection heuristics, not semantic entailment: token sets can lose word order, subject/object relationships, and associations between multiple quantities. No full parser is attempted.

`contradicted` is reserved for aligned claims with a clear number, marker, modality, or same-context negation conflict. A missing or generalized `if` restriction is conservatively `unsupported`: an `if` clause is not assumed to be an exclusive prohibition. Otherwise the default is `unsupported`.

Results include the exact reference sentence as supporting, conflicting, or merely related evidence where available. The supported-claim ratio is the number of supported claims divided by the number of claims; it is coverage, not a probability or confidence score.

## Example output

```text
Claims checked: 2
Supported-claim ratio: 50% (coverage, not confidence)

1. [SUPPORTED] You may return unopened headphones within 30 days of purchase
   Supporting evidence: Customers may return unopened headphones within 30 days of purchase.

2. [CONTRADICTED] opened headphones are eligible for return
   Conflicting evidence: Opened headphones are not eligible for return.
```

## Limitations

This is not general semantic entailment. It can miss unusual paraphrases, complex grammar, pronoun context, implicit quantities, and conditions expressed without the supported marker words. Token-set matching can lose order and relationships between entities or quantities. It also does not infer which facts are required, and a contradictory reference document is not resolved. Deterministic clause splitting can still make the wrong boundary in a complicated sentence.

An independent evaluation of the initial implementation exposed two fundamental failures: identical statements could be rejected when their verbs were absent from the small action vocabulary, and a supported sentence could be rejected when it was followed by an unsupported `and` clause. The exact-match path, complete-coverage rule, marker checks, and additional regression tests address those cases without claiming general semantic entailment.

## One improvement with more time

I would improve structured extraction of subjects, actions, quantities, and condition scopes. That would address the main weakness—distinguishing closely related facts—without adding an opaque model or a large dependency.
