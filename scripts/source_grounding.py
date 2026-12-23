"""Conservative literal grounding with sentence-local source context.

This is a text checker, not an entailment model. Ambiguous attribution and
paraphrases require independent semantic review; a matching quote alone is not
proof that the source asserts it. Decisions never use candidate grading fields.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import tempfile
import unicodedata
from pathlib import Path
from typing import Any, NamedTuple


class Grounding(NamedTuple):
    status: str
    reason: str
    excerpt: str


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.translate(str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"}))
    return re.sub(r"\s+", " ", text).strip()


def _sentences(text: str) -> list[str]:
    # Retain colons and closing quotes. Carry quotation context over sentence
    # boundaries so the middle of a quoted passage cannot become an assertion.
    parts = re.split(r'(?<=[.!?])\s+|(?<=[.!?]["\'])\s+|[\r\n]+', text)
    sentences = []
    quoted = False
    for part in parts:
        sentence = part.strip()
        if not sentence:
            continue
        sentences.append(('"' if quoted else '') + sentence)
        if sentence.count('"') % 2:
            quoted = not quoted
    return sentences


_NEGATION_CONTRACTIONS = {
    "didn't": "did not",
    "don't": "do not",
    "doesn't": "does not",
    "can't": "can not",
    "cannot": "can not",
    "couldn't": "could not",
    "won't": "will not",
    "wouldn't": "would not",
    "isn't": "is not",
    "aren't": "are not",
    "wasn't": "was not",
    "weren't": "were not",
    "hasn't": "has not",
    "haven't": "have not",
    "hadn't": "had not",
    "shouldn't": "should not",
    "mustn't": "must not",
}


def _expand_negation_contractions(text: str) -> str:
    norm = text.replace("\u2019", "'").replace("\u2018", "'")
    for short, full in _NEGATION_CONTRACTIONS.items():
        norm = re.sub(r"\b" + re.escape(short) + r"\b", full, norm, flags=re.IGNORECASE)
    return norm


def _polarity(text: str) -> tuple[str, bool] | None:
    """Compare literal propositions differing only by an explicit negator."""
    text = _expand_negation_contractions(text)
    if re.search(r"\bnot only\b|\bkhông chỉ\b|\bkhông những\b", text):
        return None
    negators = list(re.finditer(r"\b(?:not|never|không phải|không|chưa|chẳng)\b", text))
    if len(negators) > 1:
        return None
    if not negators:
        return text, False
    match = negators[0]
    return normalize(text[:match.start()] + " " + text[match.end():]), True


def _eval_match_decisions(
    claim: str,
    pattern: re.Pattern[str],
    sentences: list[str],
    decisions: list[Grounding],
) -> None:
    for index, sentence in enumerate(sentences):
        for match in pattern.finditer(sentence):
            prefix = sentence[:match.start()].strip(' \"\'')
            suffix = sentence[match.end():].strip(' .!?\"\'')
            context = prefix + " " + suffix
            previous = sentences[index - 1] if index else ""
            following = sentences[index + 1] if index + 1 < len(sentences) else ""
            if sentence.rstrip('"\'').endswith("?"):
                decisions.append(Grounding("requires_review", "source_asks_rather_than_asserts", sentence))
                continue
            if re.search(r"\b(?:following|next) (?:statement|claim|assertion)\b", previous):
                context += " " + previous
            if re.match(r"(?:this|that|the preceding|the previous) (?:statement|claim|assertion)\b", following):
                context += " " + following
            if re.match(r"(?:this|that|it) (?:is|was|has been)\b|(?:điều (?:này|đó)|đây) (?:là|không)\b", following):
                context += " " + following
            if re.search(r"\b(?:false|myth|untrue|incorrect|debunked|refuted|disproved|misleading)\b|không đúng|\bsai\b|bác bỏ", context):
                # Negated metalinguistic claims need a reader, not a second regex inference.
                if re.search(r"\b(?:not|isn't|wasn't)\s+(?:false|incorrect|a myth)\b", context):
                    decisions.append(Grounding("requires_review", "ambiguous_source_context", sentence))
                else:
                    decisions.append(Grounding("contradicts", "source_context_refutes_claim", sentence))
            elif prefix and not suffix and re.fullmatch(r"[\w .-]+\b(?:confirmed|verified|documented|validated)(?: that)?", prefix) and not re.search(r"\b(?:not|never|no|if|whether|allegedly)\b", prefix):
                decisions.append(Grounding("supports", "literal_source_assertion", sentence))
            elif prefix or suffix:
                decisions.append(Grounding("requires_review", "attributed_or_qualified_source_span", sentence))
            elif sentence.strip().startswith(('"', "'")):
                decisions.append(Grounding("requires_review", "unattributed_source_quote", sentence))
            else:
                decisions.append(Grounding("supports", "literal_source_assertion", sentence))


def assess_source_context(source: str, statement: str) -> Grounding:
    """Return literal support, contradiction, or an explicit review route.

    No arbitrary character window: an unrelated entity in an adjacent sentence
    cannot negate a claim. Normalization precedes both locating and interpreting
    spans, preventing whitespace and Unicode from bypassing context checks.
    """
    claim = normalize(re.sub(r"\[C\d+\]", "", statement)).strip(' .!?"\'')
    if not claim:
        return Grounding("requires_review", "empty_claim", "")
    if normalize(statement).rstrip('"\'').endswith("?"):
        return Grounding("requires_review", "claim_is_a_question", "")
    pattern = re.compile(r"(?<!\w)" + re.escape(claim) + r"(?!\w)")
    decisions: list[Grounding] = []
    norm_source = normalize(source)
    sentences = _sentences(norm_source)
    _eval_match_decisions(claim, pattern, sentences, decisions)

    # Multi-sentence verbatim support across consecutive sentence windows or full normalized source.
    if not decisions and (len(_sentences(claim)) > 1 or re.search(r"[.!?]\s+", claim)):
        for window_size in (2, 3):
            for idx in range(0, max(0, len(sentences) - window_size + 1)):
                chunk = sentences[idx : idx + window_size]
                if any(s.lstrip().startswith(('"', "'")) or s.rstrip('"\'').endswith("?") for s in chunk):
                    continue
                window = " ".join(chunk)
                if pattern.search(window):
                    _eval_match_decisions(claim, pattern, [window], decisions)
                    if decisions:
                        break
            if decisions:
                break
        if not decisions and not norm_source.lstrip().startswith(('"', "'")):
            m_full = pattern.search(norm_source)
            if m_full:
                prefix = norm_source[: m_full.start()].strip(' "\'')
                suffix = norm_source[m_full.end() :].strip(' .!?"\'')
                context = prefix + " " + suffix
                if re.search(r"\b(?:false|myth|untrue|incorrect|debunked|refuted|disproved|misleading)\b|không đúng|\bsai\b|bác bỏ", context):
                    decisions.append(Grounding("contradicts", "source_context_refutes_claim", norm_source[m_full.start() : m_full.end()]))
                elif not re.search(r"\b(?:not|never|no|if|whether|allegedly)\b", prefix):
                    decisions.append(Grounding("supports", "literal_source_assertion", norm_source[m_full.start() : m_full.end()]))

    # Only an asserted same-proposition negation is a conflict. Quoted negatives
    # and questions do not become factual counter-evidence through punctuation stripping.
    polarity = _polarity(claim)
    if polarity is not None:
        for sentence in sentences:
            proposition = re.sub(r"^(?:however|in fact|actually|tuy nhiên|thực tế)[,:]?\s+", "", sentence)
            if proposition.startswith(('"', "'")) or proposition.rstrip('"\'').endswith("?"):
                continue
            other = _polarity(proposition.strip(' .!'))
            if other is not None and other[0] == polarity[0] and other[1] != polarity[1]:
                decisions.append(Grounding("contradicts", "same_entity_opposite_assertion", sentence))
    statuses = {d.status for d in decisions}
    if "contradicts" in statuses:
        return next(d for d in decisions if d.status == "contradicts")
    if "requires_review" in statuses:
        return next(d for d in decisions if d.status == "requires_review")
    if decisions:
        return decisions[0]
    return Grounding("requires_review", "semantic_paraphrase_requires_review", "")


def detect_context_refutation(source: str, quote: str, statement: str) -> tuple[bool, str]:
    result = assess_source_context(source, statement or quote)
    return result.status == "contradicts", result.reason if result.status == "contradicts" else ""


_GROUNDING_STOPWORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "into", "about", "more", "than", "when",
    "của", "và", "các", "những", "trong", "cho", "với", "được", "không", "một",
    "này", "khi", "như", "từ", "về", "để", "tại", "theo", "trên", "là", "có",
})


def _content_tokens(text: str) -> set[str]:
    norm = normalize(text)
    return {
        tok
        for tok in re.findall(r"[^\W_]{2,}", norm, flags=re.UNICODE)
        if tok not in _GROUNDING_STOPWORDS and not tok.isdigit()
    }


def _numeric_tokens(text: str) -> set[str]:
    norm = re.sub(
        r"(\d+(?:[.,:/-]\d+)*)\s*(?:%|percent\b|phần\s+trăm\b)",
        r"\1%",
        normalize(text),
    )
    return set(re.findall(r"\d+(?:[.,:/-]\d+)*%?", norm))


def _canonical_quantities(text: str) -> set[str]:
    """Normalize decimal commas, thousand separators, bps/% equivalents, and EN/VI multipliers."""
    norm = normalize(text)
    out: set[str] = set(_numeric_tokens(text))

    # Basis points <-> percentage points equivalence (50 bps <-> 0.5%)
    for match in re.finditer(r"([+-]?\d+(?:[.,]\d+)?)\s*(?:bps|basis\s+points?|điểm\s+cơ\s+bản)\b", norm):
        num = float(match.group(1).replace(",", "."))
        pct = num / 100.0
        out.add(f"pct:{pct:g}%")
        out.add(f"num:{pct:g}")

    for match in re.finditer(r"([+-]?\d+(?:[.,]\d+)?)\s*(?:%|percent\b|phần\s+trăm\b|điểm\s+phần\s+trăm\b)", norm):
        num = float(match.group(1).replace(",", "."))
        out.add(f"pct:{num:g}%")
        out.add(f"num:{num:g}")

    # Scale multipliers (million / triệu, billion / tỷ)
    for match in re.finditer(r"([+-]?\d+(?:[.,]\d+)?)\s*(billion|tỷ|million|triệu)\b", norm):
        val = float(match.group(1).replace(",", "."))
        unit = match.group(2)
        mult = 1e9 if unit in {"billion", "tỷ"} else 1e6
        out.add(f"num:{val * mult:g}")

    # Plain decimals / thousand-separated numbers (skip multi-part dates/versions like 3.4.1 or 2026-12-01)
    for match in re.finditer(r"(?<![./:-])\b(\d+(?:[.,]\d+)*)\b(?![./:-])", norm):
        tok = match.group(1)
        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", tok):
            out.add("num:" + tok.replace(".", "").replace(",", ""))
        elif tok.count(",") == 1 and "." not in tok:
            try:
                out.add(f"num:{float(tok.replace(',', '.')):g}")
            except ValueError:
                pass
        elif tok.count(".") == 1 and "," not in tok:
            try:
                out.add(f"num:{float(tok):g}")
            except ValueError:
                pass
        elif tok.isdigit():
            out.add(f"num:{int(tok)}")
    return out


_BILINGUAL_CONCEPT_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"federal", "reserve", "fed", "central", "bank", "ngân", "hàng", "trung", "ương", "nhnn"}),
    frozenset({"rate", "interest", "policy", "lãi", "suất", "điều", "hành"}),
    frozenset({"raise", "raised", "raises", "increase", "increased", "increases", "hike", "hiked", "tăng", "nâng"}),
    frozenset({"cut", "cuts", "reduce", "reduced", "reduces", "lower", "lowered", "decrease", "giảm", "hạ"}),
    frozenset({"inflation", "cpi", "lạm", "phát"}),
    frozenset({"gdp", "output", "growth", "tăng", "trưởng", "sản", "lượng"}),
    frozenset({"unemployment", "jobless", "thất", "nghiệp"}),
    frozenset({"revenue", "sales", "doanh", "thu"}),
    frozenset({"profit", "earnings", "lợi", "nhuận"}),
    frozenset({"price", "prices", "cost", "giá", "chi", "phí"}),
    frozenset({"release", "released", "version", "phát", "hành", "phiên", "bản"}),
    frozenset({"emission", "emissions", "co2", "phát", "thải"}),
    frozenset({"temperature", "warming", "nhiệt", "độ", "nóng"}),
    frozenset({"debt", "deficit", "nợ", "thâm", "hụt"}),
    frozenset({"reserve", "reserves", "dự", "trữ"}),
    frozenset({"export", "exports", "xuất", "khẩu"}),
    frozenset({"import", "imports", "nhập", "khẩu"}),
)


def _concept_ids(text: str) -> set[int]:
    tokens = _content_tokens(text)
    matched: set[int] = set()
    for idx, group in enumerate(_BILINGUAL_CONCEPT_GROUPS):
        if tokens & group:
            matched.add(idx)
    return matched


def _quantities_compatible(claim_q: set[str], source_q: set[str], claim_raw_nums: set[str], source_raw_nums: set[str]) -> bool:
    if not claim_raw_nums:
        return True
    if claim_raw_nums <= source_raw_nums:
        return True
    # Every raw numeric token in claim must find at least one canonical equivalent in source_q
    for raw in claim_raw_nums:
        canon_raw = _canonical_quantities(raw)
        if not (canon_raw & source_q):
            # Also check bps/% form parsed with its trailing context from claim_q
            return False
    return True


def _has_negator(text: str) -> bool:
    expanded = _expand_negation_contractions(normalize(text))
    return bool(re.search(r"\b(?:not|never|no|false|incorrect|không|chưa|chẳng|sai|bác bỏ)\b", expanded))


_COMPOUND_CLAUSE_SPLIT_RE = re.compile(
    r"\s*(?:;\s*|\b(?:and|while|whereas|but|và|nhưng|trong khi)\b)\s*",
    re.IGNORECASE,
)


def _split_explicit_compound_clauses(statement: str) -> list[str]:
    """Split only on explicit coordinating conjunctions when every clause has lexical anchors."""
    cleaned = re.sub(r"\[(?:C\d+|ref:[^\]]+)\]", "", statement).strip()
    parts = [part.strip(" .,;:") for part in _COMPOUND_CLAUSE_SPLIT_RE.split(cleaned) if part.strip(" .,;:")]
    if len(parts) < 2:
        return []
    for part in parts:
        toks = _content_tokens(part)
        nums = _numeric_tokens(part)
        if len(toks) < 2 and not (len(toks) >= 1 and len(nums) >= 1):
            return []
    return parts


def _assess_single_statement_grounding(source: str, statement: str) -> dict[str, Any]:
    """Evaluate a single (non-split) statement for literal or paraphrase grounding."""
    base = assess_source_context(source, statement)
    if base.status == "supports":
        return {
            "status": "literal_supported",
            "reason": base.reason,
            "excerpt": base.excerpt,
            "token_overlap": 1.0,
            "numeric_match": True,
        }
    if base.status == "contradicts":
        return {
            "status": "contradicted",
            "reason": base.reason,
            "excerpt": base.excerpt,
            "token_overlap": 0.0,
            "numeric_match": False,
        }
    if base.reason != "semantic_paraphrase_requires_review":
        return {
            "status": "ungrounded_requires_review",
            "reason": base.reason,
            "excerpt": base.excerpt,
            "token_overlap": 0.0,
            "numeric_match": True,
        }

    claim_clean = re.sub(r"\[C\d+\]", "", statement)
    claim_tokens = _content_tokens(claim_clean)
    claim_nums = _numeric_tokens(claim_clean)
    claim_quant = _canonical_quantities(claim_clean)
    claim_concepts = _concept_ids(claim_clean)
    claim_neg = _has_negator(claim_clean)
    if not claim_tokens and not claim_nums:
        return {
            "status": "ungrounded_requires_review",
            "reason": "empty_content_tokens",
            "excerpt": "",
            "token_overlap": 0.0,
            "numeric_match": False,
        }

    best_overlap = 0.0
    best_sentence = ""
    best_nums: set[str] = set()
    best_quant: set[str] = set()
    best_concept_hits = 0
    best_cross_sentence = ""
    best_cross_quant: set[str] = set()
    clean_sentences = [
        sentence
        for sentence in _sentences(source)
        if not (sentence.strip().startswith(('"', "'")) or sentence.strip().endswith("?"))
    ]
    candidates = list(clean_sentences)
    if len(_sentences(claim_clean)) > 1:
        for window_size in (2, 3):
            for idx in range(0, max(0, len(clean_sentences) - window_size + 1)):
                candidates.append(" ".join(clean_sentences[idx : idx + window_size]))

    for sentence in candidates:
        sent_tokens = _content_tokens(sentence)
        overlap = len(claim_tokens & sent_tokens) / max(1, len(claim_tokens))
        if overlap > best_overlap:
            best_overlap = overlap
            best_sentence = sentence
            best_nums = _numeric_tokens(sentence)
            best_quant = _canonical_quantities(sentence)
        if claim_concepts:
            c_hits = len(claim_concepts & _concept_ids(sentence))
            if c_hits > best_concept_hits:
                best_concept_hits = c_hits
                best_cross_sentence = sentence
                best_cross_quant = _canonical_quantities(sentence)

    if best_overlap >= 0.5:
        sent_neg = _has_negator(best_sentence)
        numeric_ok = (claim_nums <= best_nums) or (bool(claim_quant) and (claim_quant & best_quant) == claim_quant) or _quantities_compatible(claim_quant, best_quant, claim_nums, best_nums)
        if not numeric_ok and claim_quant and best_quant:
            # Handle unit conversions where bps in claim/source maps to pct:X% in best_quant
            claim_pcts = {q for q in claim_quant if q.startswith("pct:") or q.startswith("num:")}
            numeric_ok = bool(claim_pcts) and claim_pcts.issubset(best_quant)
        if sent_neg != claim_neg:
            return {
                "status": "contradicted",
                "reason": "paraphrase_polarity_mismatch",
                "excerpt": best_sentence,
                "token_overlap": round(best_overlap, 4),
                "numeric_match": numeric_ok,
            }
        if claim_nums and not numeric_ok and best_nums:
            return {
                "status": "contradicted",
                "reason": "numeric_mismatch_in_matching_context",
                "excerpt": best_sentence,
                "token_overlap": round(best_overlap, 4),
                "numeric_match": False,
            }
        if best_overlap >= 0.6 and numeric_ok:
            return {
                "status": "paraphrase_supported",
                "reason": "token_and_numeric_paraphrase_overlap",
                "excerpt": best_sentence,
                "token_overlap": round(best_overlap, 4),
                "numeric_match": True,
            }

    if best_cross_sentence and best_concept_hits >= 2 and claim_quant:
        sent_neg = _has_negator(best_cross_sentence)
        quant_tokens = {q for q in claim_quant if q.startswith(("pct:", "num:"))}
        quant_ok = bool(quant_tokens) and quant_tokens.issubset(best_cross_quant)
        if quant_ok and sent_neg == claim_neg:
            return {
                "status": "paraphrase_supported",
                "reason": "cross_lingual_quantity_and_concept_overlap",
                "excerpt": best_cross_sentence,
                "token_overlap": round(best_overlap, 4),
                "numeric_match": True,
            }

    return {
        "status": "ungrounded_requires_review",
        "reason": "insufficient_paraphrase_support",
        "excerpt": best_sentence,
        "token_overlap": round(best_overlap, 4),
        "numeric_match": (claim_nums <= best_nums) if best_sentence else False,
    }


def assess_paraphrase_grounding(source: str, statement: str) -> dict[str, Any]:
    """Evaluate literal or paraphrase grounding with conservative per-clause guard for explicit compound claims."""
    base = assess_source_context(source, statement)
    if base.status == "supports":
        return {
            "status": "literal_supported",
            "reason": base.reason,
            "excerpt": base.excerpt,
            "token_overlap": 1.0,
            "numeric_match": True,
        }
    if base.status == "contradicts":
        return {
            "status": "contradicted",
            "reason": base.reason,
            "excerpt": base.excerpt,
            "token_overlap": 0.0,
            "numeric_match": False,
        }

    clauses = _split_explicit_compound_clauses(statement)
    if clauses:
        clause_toks_list = [_content_tokens(c) for c in clauses]
        clause_nums_list = [_numeric_tokens(c) for c in clauses]
        clause_results = []
        for idx, clause in enumerate(clauses):
            res = _assess_single_statement_grounding(source, clause)
            if res["status"] in {"paraphrase_supported", "contradicted"}:
                other_toks = set().union(*(clause_toks_list[j] for j in range(len(clauses)) if j != idx))
                distinctive_toks = clause_toks_list[idx] - other_toks
                other_nums = set().union(*(clause_nums_list[j] for j in range(len(clauses)) if j != idx))
                distinctive_nums = clause_nums_list[idx] - other_nums
                excerpt = res.get("excerpt", "")
                excerpt_toks = _content_tokens(excerpt)
                excerpt_nums = _numeric_tokens(excerpt)
                missing_tok_anchor = bool(distinctive_toks) and not bool(distinctive_toks & excerpt_toks)
                missing_num_anchor = bool(distinctive_nums) and not bool(distinctive_nums & excerpt_nums) and not bool(res.get("numeric_match"))
                if missing_tok_anchor or missing_num_anchor:
                    res = {
                        "status": "ungrounded_requires_review",
                        "reason": "compound_clause_missing_distinctive_anchor",
                        "excerpt": excerpt,
                        "token_overlap": res.get("token_overlap", 0.0),
                        "numeric_match": False,
                    }
            clause_results.append(res)
        for res in clause_results:
            if res["status"] == "contradicted":
                return {
                    "status": "contradicted",
                    "reason": "compound_clause_contradicted",
                    "excerpt": res.get("excerpt", ""),
                    "token_overlap": res.get("token_overlap", 0.0),
                    "numeric_match": bool(res.get("numeric_match", False)),
                }
        if all(res["status"] in {"literal_supported", "paraphrase_supported"} for res in clause_results):
            excerpts = [res["excerpt"] for res in clause_results if res.get("excerpt")]
            return {
                "status": "paraphrase_supported",
                "reason": "compound_all_clauses_supported",
                "excerpt": " | ".join(excerpts),
                "token_overlap": round(min(float(res.get("token_overlap", 0.0)) for res in clause_results), 4),
                "numeric_match": True,
            }
        first_ungrounded = next(
            (res for res in clause_results if res["status"] not in {"literal_supported", "paraphrase_supported"}),
            clause_results[0],
        )
        return {
            "status": "ungrounded_requires_review",
            "reason": "compound_clause_requires_review",
            "excerpt": first_ungrounded.get("excerpt", ""),
            "token_overlap": round(min(float(res.get("token_overlap", 0.0)) for res in clause_results), 4),
            "numeric_match": all(bool(res.get("numeric_match", False)) for res in clause_results),
        }

    return _assess_single_statement_grounding(source, statement)


def _map_paraphrase_to_support(paraphrase_status: str) -> str:
    if paraphrase_status in {"literal_supported", "paraphrase_supported"}:
        return "supports"
    if paraphrase_status == "contradicted":
        return "contradicts"
    return "requires_review"


def _compound_rejection_codes(assessment: dict[str, Any]) -> list[str]:
    """Stable C01 diagnostic for an evaluated, unsupported explicit compound."""
    reason = assessment.get("reason")
    if reason in {"compound_clause_contradicted", "compound_clause_requires_review",
                  "compound_clause_missing_distinctive_anchor"} and _map_paraphrase_to_support(
                      str(assessment.get("status", ""))) != "supports":
        from execution_evidence import REASON_COMPOUND_CLAIM_UNSUPPORTED
        return [REASON_COMPOUND_CLAIM_UNSUPPORTED]
    return []


def audit_ledger_grounding(
    ledger_path: Path,
    workspace_dir: Path | None = None,
    *,
    strict: bool = False,
) -> dict[str, Any]:
    """Audit claim rows in an evidence-ledger CSV using shared verified snapshot accessor (C01)."""
    import execution_evidence as _ee

    ev_index = _ee.load_evidence_index(workspace_dir) if workspace_dir else None

    with ledger_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    findings: list[dict[str, Any]] = []
    bindings: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    integrity_counts: dict[str, int] = {}
    support_counts: dict[str, int] = {}

    for row in rows:
        if (row.get("record_type") or "").strip().lower() not in {"", "claim"}:
            continue
        claim_id = (row.get("claim_id") or "").strip()
        claim_text = (row.get("claim") or "").strip()
        if not claim_id or not claim_text:
            continue

        if workspace_dir is not None:
            resolved = _ee.resolve_verified_snapshot(
                workspace_dir, row, index=ev_index, strict=strict
            )
        else:
            src_url = (row.get("source_url") or "").strip() or None
            resolved = _ee.VerifiedSnapshotResult(
                claim_id=claim_id,
                binding_id=f"gb:{claim_id}",
                integrity_status="legacy_unverified",
                reason_codes=[_ee.REASON_LEGACY_UNVERIFIED, _ee.REASON_MISSING_CAPTURE_BINDING],
                source_url=src_url,
            )

        integrity_status = resolved.integrity_status
        reason_codes = list(resolved.reason_codes)

        if integrity_status == "verified" and resolved.text is not None:
            assessment = assess_paraphrase_grounding(resolved.text, claim_text)
            support_status = _map_paraphrase_to_support(assessment["status"])
        elif integrity_status in {"missing", "mismatch", "invalid"}:
            # Integrity failure is never conflated with contradiction; semantic support is not evaluated.
            assessment = {
                "status": "unverified",
                "reason": reason_codes[0] if reason_codes else "integrity_failure",
                "excerpt": "",
                "token_overlap": 0.0,
                "numeric_match": False,
            }
            support_status = "not_evaluated"
        else:
            # legacy_unverified (either ledger-only or legacy snapshot without capture record)
            if strict:
                assessment = {
                    "status": "unverified",
                    "reason": reason_codes[0] if reason_codes else _ee.REASON_LEGACY_UNVERIFIED,
                    "excerpt": "",
                    "token_overlap": 0.0,
                    "numeric_match": False,
                }
                support_status = "not_evaluated"
            elif resolved.text is not None:
                assessment = assess_paraphrase_grounding(resolved.text, claim_text)
                support_status = _map_paraphrase_to_support(assessment["status"])
            else:
                quote = (row.get("quote_or_anchor") or "").strip()
                evidence = (row.get("evidence") or "").strip()
                assessment = assess_paraphrase_grounding(quote, claim_text) if quote else None
                if assessment is None or assessment["status"] not in {"literal_supported", "paraphrase_supported", "contradicted"}:
                    if evidence:
                        ev_assessment = assess_paraphrase_grounding(evidence, claim_text)
                        if (
                            ev_assessment["status"] == "ungrounded_requires_review"
                            and ev_assessment["reason"] == "attributed_or_qualified_source_span"
                            and quote
                            and not _has_negator(evidence)
                            and not re.search(r"\b(?:if|whether|allegedly|rumor|unverified)\b", normalize(evidence))
                        ):
                            combined = f"{quote}. {evidence}"
                            q_tokens = _content_tokens(claim_text)
                            c_tokens = _content_tokens(combined)
                            q_nums = _numeric_tokens(claim_text)
                            c_nums = _numeric_tokens(combined)
                            overlap = len(q_tokens & c_tokens) / max(1, len(q_tokens))
                            if overlap >= 0.6 and (q_nums <= c_nums) and (_has_negator(claim_text) == _has_negator(combined)):
                                ev_assessment = {
                                    "status": "paraphrase_supported",
                                    "reason": "token_and_numeric_paraphrase_overlap",
                                    "excerpt": quote,
                                    "token_overlap": round(overlap, 4),
                                    "numeric_match": True,
                                }
                        assessment = ev_assessment
                    elif assessment is None:
                        assessment = assess_paraphrase_grounding("", claim_text)
                support_status = _map_paraphrase_to_support(assessment["status"])

        status = assessment["status"]
        counts[status] = counts.get(status, 0) + 1
        integrity_counts[integrity_status] = integrity_counts.get(integrity_status, 0) + 1
        support_counts[support_status] = support_counts.get(support_status, 0) + 1
        semantic_codes = _compound_rejection_codes(assessment) if integrity_status == "verified" else []
        reason_codes = list(dict.fromkeys(reason_codes + semantic_codes))
        bindings.append(resolved.to_binding_dict(support_status=support_status, extra_reasons=semantic_codes))
        findings.append({
            "claim_id": claim_id,
            "binding_id": resolved.binding_id,
            "integrity_status": integrity_status,
            "support_status": support_status,
            "reason_codes": reason_codes,
            **assessment,
        })

    sidecar = (
        _ee.build_grounding_bindings_sidecar(workspace_dir or ledger_path.parent, ledger_path, bindings)
        if ledger_path.is_file()
        else None
    )
    strict_ok = all(
        f["integrity_status"] == "verified" and f["support_status"] == "supports"
        for f in findings
    )
    return {
        "contract_version": _ee.GROUNDING_BINDINGS_CONTRACT_VERSION,
        "verifier_version": _ee.GROUNDING_BINDINGS_VERIFIER_VERSION,
        "strict": strict,
        "strict_ok": strict_ok,
        "total_claims": len(findings),
        "counts": counts,
        "integrity_counts": integrity_counts,
        "support_counts": support_counts,
        "findings": findings,
        "grounding_bindings": sidecar,
    }


def _cmd_self_test() -> int:
    assert assess_source_context("The server is secure.", "The server is secure.").status == "supports"
    assert assess_source_context("The server is secure. The server is not secure.", "The server is secure.").status == "contradicts"

    para_ok = assess_paraphrase_grounding(
        "In September 2026, the Federal Reserve raised the policy rate by 25 bps to curb inflation.",
        "Federal Reserve raised policy rate 25 bps in 2026",
    )
    assert para_ok["status"] == "paraphrase_supported", para_ok

    para_num_bad = assess_paraphrase_grounding(
        "In September 2026, the Federal Reserve raised the policy rate by 25 bps to curb inflation.",
        "Federal Reserve raised policy rate 50 bps in 2026",
    )
    assert para_num_bad["status"] == "contradicted", para_num_bad

    with tempfile.TemporaryDirectory() as tmp:
        ledger = Path(tmp) / "ledger.csv"
        ledger.write_text(
            "claim_id,claim,evidence,quote_or_anchor,record_type,source_url\n"
            "C1,OpenAlex returns up to 200 works per page,OpenAlex API returns up to 200 works per page each request,,claim,https://docs.openalex.org\n",
            encoding="utf-8",
        )
        audit = audit_ledger_grounding(ledger)
        assert audit["total_claims"] == 1 and audit["counts"].get("paraphrase_supported") == 1, audit

    print("source_grounding self-test ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DRS-1.1 Literal and Paraphrase Source Grounding Verifier")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_chk = sub.add_parser("check", help="Check a claim against a source text file")
    p_chk.add_argument("--source-file", required=True, help="Path to source text file")
    p_chk.add_argument("--claim", required=True, help="Claim text to verify")

    p_aud = sub.add_parser("audit-ledger", help="Audit claims in an evidence-ledger CSV")
    p_aud.add_argument("--ledger", required=True, help="Path to evidence-ledger.csv")
    p_aud.add_argument("--workspace", default="", help="Optional workspace directory with capture-records.json")
    p_aud.add_argument("--out", default="", help="Optional JSON output path")
    p_aud.add_argument("--bindings-out", default="", help="Optional path to write grounding-bindings.json sidecar")
    p_aud.add_argument("--strict", action="store_true", help="Fail unless all claims have verified capture integrity and supports status")

    sub.add_parser("self-test", help="Run offline source_grounding self-tests")

    args = parser.parse_args(argv)
    if args.cmd == "self-test":
        return _cmd_self_test()
    if args.cmd == "check":
        src = Path(args.source_file).read_text(encoding="utf-8", errors="replace")
        print(json.dumps(assess_paraphrase_grounding(src, args.claim), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "audit-ledger":
        ws = Path(args.workspace) if args.workspace else None
        payload = audit_ledger_grounding(Path(args.ledger), workspace_dir=ws, strict=bool(args.strict))
        rendered = json.dumps(payload, indent=2, ensure_ascii=False)
        if args.bindings_out and payload.get("grounding_bindings") is not None:
            Path(args.bindings_out).write_text(
                json.dumps(payload["grounding_bindings"], indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        if args.out:
            Path(args.out).write_text(rendered + "\n", encoding="utf-8")
            print(f"wrote {args.out}")
        else:
            print(rendered)
        if args.strict and not payload.get("strict_ok", False):
            return 1
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
