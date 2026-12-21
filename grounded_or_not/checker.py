"""Conservative, standard-library-only checks for claims against reference text."""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class ClaimResult:
    claim: str
    verdict: str
    evidence: str | None
    evidence_kind: str
    explanation: str


@dataclass(frozen=True)
class CheckResult:
    claims: tuple[ClaimResult, ...]

    @property
    def supported_ratio(self) -> float:
        """Proportion of claims marked supported, not a confidence score."""
        if not self.claims:
            return 0.0
        return sum(claim.verdict == "supported" for claim in self.claims) / len(self.claims)


_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "than", "that", "this",
    "these", "those", "to", "of", "in", "on", "for", "from", "by", "with", "as",
    "at", "into", "within", "during", "after", "before", "is", "are", "be", "was",
    "were", "being", "been", "it", "they", "them", "their", "you", "your", "we",
    "our", "may", "might", "can", "could", "will", "would", "should", "must", "do",
    "does", "did", "has", "have", "had", "only", "also", "not", "no", "none",
}
_NEGATIONS = {"not", "no", "never", "without", "cannot", "can't", "isn't", "aren't"}
_CONDITIONS = {"if", "unless", "only", "except", "provided", "required", "must"}
_PERMISSION = {"may", "can", "could", "might"}
_OBLIGATION = {"must", "required", "need", "needs", "shall"}
_TEMPORAL = {"before", "after", "within", "during", "until", "since"}
_DIRECTIONAL = {"above", "below", "over", "under"}
_SYNONYMS = {
    # A deliberately tiny set of general paraphrases, not a domain ontology.
    "ask": "request", "asks": "request", "asked": "request", "requesting": "request",
    "buy": "purchase", "buys": "purchase", "bought": "purchase", "purchases": "purchase",
    "eligible": "available", "eligibility": "available",
}
_NUMBER_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "thirty": "30",
}


def _canonical(token: str) -> str:
    """Handle a few transparent inflections without pretending to be a stemmer."""
    explicit = {
        "changed": "change", "changes": "change", "covers": "cover", "covered": "cover",
        "requests": "request", "requested": "request", "loaned": "loan", "processed": "process",
        "activated": "activate", "accepts": "accept", "accepted": "accept",
        "processing": "process",
    }
    if token in explicit:
        return explicit[token]
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith("ing") and len(token) > 5:
        return token[:-3]
    if token.endswith("s") and len(token) > 3:
        return token[:-1]
    return token


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]


def _looks_like_clause(text: str) -> bool:
    words = _tokens(text)
    # Requiring a verb-like word prevents "refunds and exchanges" from splitting.
    return bool(set(words) & {"is", "are", "was", "were", "be", "has", "have", "can", "may", "will", "must", "does", "do", "request", "requests", "receive", "receives", "process", "processed", "cost", "costs", "expire", "expires", "allow", "allows", "cover", "covers", "require", "requires"}) or any(word.endswith(("ed", "ing", "s")) for word in words[1:])


def _split_claims(sentence: str) -> list[str]:
    """Split only conjunctions whose two sides look independently factual."""
    pieces = [piece.strip(" ,") for piece in re.split(r";", sentence) if piece.strip(" ,")]
    output: list[str] = []
    for piece in pieces:
        parts = re.split(r"\s+(and|but|while)\s+", piece, flags=re.IGNORECASE)
        if len(parts) == 1:
            output.append(piece)
            continue
        current = parts[0]
        for index in range(1, len(parts), 2):
            conjunction, right = parts[index], parts[index + 1]
            left_ok = _looks_like_clause(current)
            right_ok = _looks_like_clause(right)
            # Conditions remain attached to the claim that they qualify.
            conditional = bool(re.search(r"\b(if|unless|provided that)\b", right, re.IGNORECASE))
            if left_ok and right_ok and not conditional:
                output.append(current.strip(" ,"))
                current = right
            else:
                current = f"{current} {conjunction} {right}"
        output.append(current.strip(" ,"))
    return [item for item in output if item]


def _tokens(text: str) -> list[str]:
    raw = re.findall(r"\d+(?:\.\d+)?|[a-z]+(?:n't)?", text.lower())
    return [_NUMBER_WORDS.get(token, token) for token in raw]


def _content_tokens(text: str) -> set[str]:
    return {_canonical(_SYNONYMS.get(token, token)) for token in _tokens(text) if token not in _STOPWORDS}


def _numbers(text: str) -> set[str]:
    return {token for token in _tokens(text) if re.fullmatch(r"\d+(?:\.\d+)?", token)}


def _negated(text: str) -> bool:
    return bool(set(_tokens(text)) & _NEGATIONS)


def _conditions(text: str) -> set[str]:
    return set(_tokens(text)) & _CONDITIONS


def _modal_group(text: str) -> str | None:
    words = set(_tokens(text))
    if words & _OBLIGATION:
        return "obligation"
    if words & _PERMISSION:
        return "permission"
    return None


def _meaning_markers(text: str) -> set[str]:
    return set(_tokens(text)) & (_TEMPORAL | _DIRECTIONAL)


def _exact_key(text: str) -> str:
    """Normalize casing, whitespace, and only harmless sentence-ending punctuation."""
    normalized = re.sub(r"\s+", " ", text.strip().lower())
    return re.sub(r"[.!?]+$", "", normalized).strip()


def _verb_tokens(text: str) -> set[str]:
    verbs = {"request", "change", "process", "receive", "expire", "allow", "cover", "require", "cost", "ship", "cancel", "renew", "available", "eligible", "last", "take", "refundable"}
    return {_canonical(_SYNONYMS.get(token, token)) for token in _tokens(text) if _canonical(token) in verbs or token.endswith(("ed", "ing"))}


def _score(claim: str, reference: str) -> tuple[float, set[str], set[str]]:
    claim_tokens = _content_tokens(claim)
    reference_tokens = _content_tokens(reference)
    overlap = claim_tokens & reference_tokens
    coverage = len(overlap) / len(claim_tokens) if claim_tokens else 0.0
    action_overlap = _verb_tokens(claim) & _verb_tokens(reference)
    return coverage, action_overlap, overlap


def _evaluate(claim: str, references: list[str]) -> ClaimResult:
    exact = next((reference for reference in references if _exact_key(claim) == _exact_key(reference)), None)
    if exact is not None:
        return ClaimResult(claim, "supported", exact, "supporting", "The claim matches the reference sentence after presentation-only normalization.")

    candidates = []
    for reference in references:
        coverage, actions, overlap = _score(claim, reference)
        if overlap:
            candidates.append((coverage, len(actions), reference, actions))
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    if not candidates:
        return ClaimResult(claim, "unsupported", None, "none", "No reference passage shares enough meaningful content with this claim.")

    related = candidates[0]
    conflicts: list[tuple[float, str, str]] = []
    claim_numbers = _numbers(claim)
    claim_negation = _negated(claim)
    claim_conditions = _conditions(claim)
    claim_modal = _modal_group(claim)
    claim_markers = _meaning_markers(claim)

    for coverage, action_count, evidence, _ in candidates:
        evidence_numbers = _numbers(evidence)
        evidence_conditions = _conditions(evidence)
        evidence_modal = _modal_group(evidence)
        evidence_markers = _meaning_markers(evidence)
        aligned = coverage >= 0.55 and (action_count > 0 or coverage == 1.0)
        same_numbers = claim_numbers == evidence_numbers
        same_negation = claim_negation == _negated(evidence)
        same_conditions = claim_conditions == evidence_conditions
        same_markers = claim_markers == evidence_markers
        same_modal = claim_modal == evidence_modal

        # Full claim coverage prevents an absent modifier such as "instantly" from passing.
        if aligned and coverage == 1.0 and same_numbers and same_negation and same_conditions and same_markers and same_modal:
            return ClaimResult(claim, "supported", evidence, "supporting", "The reference states the same subject, action, and factual details.")

        # An `if` condition is not assumed to be exclusive. Conditional context mismatch
        # therefore remains unsupported unless the claim also has an independently clear conflict.
        conditional_context_matches = same_conditions
        number_conflict = bool(claim_numbers and evidence_numbers and not same_numbers)
        marker_conflict = bool(claim_markers and evidence_markers and not same_markers)
        modality_conflict = bool(claim_modal and evidence_modal and claim_modal != evidence_modal)
        negation_conflict = not same_negation and conditional_context_matches
        if aligned and (number_conflict or marker_conflict or modality_conflict or negation_conflict):
            if number_conflict:
                reason = "The subject and action align, but the numerical details conflict."
            elif marker_conflict:
                reason = "The subject and action align, but a temporal or directional relationship conflicts."
            elif modality_conflict:
                reason = "The subject and action align, but permission and obligation are different."
            else:
                reason = "The reference and claim use opposite negation in the same condition context."
            conflicts.append((coverage, evidence, reason))

    if conflicts:
        _, evidence, reason = max(conflicts, key=lambda item: item[0])
        return ClaimResult(claim, "contradicted", evidence, "conflicting", reason)

    coverage, _, evidence, _ = related
    if coverage >= 0.25:
        return ClaimResult(claim, "unsupported", evidence, "related", "This is related reference text, but it does not establish all details of the claim.")
    return ClaimResult(claim, "unsupported", None, "none", "The reference does not provide sufficient evidence for this claim.")


def check_answer(reference: str, answer: str) -> CheckResult:
    """Check every conservatively extracted answer claim against reference text."""
    if not reference or not reference.strip():
        raise ValueError("reference text must not be empty")
    if not answer or not answer.strip():
        raise ValueError("answer text must not be empty")
    reference_sentences = _sentences(reference)
    claims = [claim for sentence in _sentences(answer) for claim in _split_claims(sentence)]
    return CheckResult(tuple(_evaluate(claim, reference_sentences) for claim in claims))
