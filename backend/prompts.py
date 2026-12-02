"""Step 3 of the analysis pipeline: the prompt + structured output schema.

Gemini is told to fill the AnalysisResult schema below, so its reply is always
parseable JSON rather than free-form text. Keep this file separate from the
pipeline code so non-engineers on the team can tune the wording safely.
"""

from typing import Literal

from pydantic import BaseModel, Field

from messages import LANGUAGE_NAMES, normalize_lang


class ClauseFlag(BaseModel):
    """One risky/unclear clause the model found in the contract."""

    clause_text: str = Field(
        description=(
            "VERBATIM excerpt copied character-for-character from the contract, "
            "including original punctuation and capitalization. Never paraphrase."
        )
    )
    risk_level: Literal["High", "Medium", "Low"]
    explanation: str = Field(
        description="Plain-language, hedged explanation of why the clause was flagged."
    )


MAX_FLAGS = 12  # single source of truth: used in the prompt text AND the cap


class ContractSummary(BaseModel):
    """Neutral, plain-language snapshot of the contract (US6)."""

    contract_type: str = Field(
        default="",
        description='Short contract type, e.g. "Freelance services agreement".'
    )
    parties: list[str] = Field(
        default_factory=list,
        description="Names/roles of the parties exactly as written in the contract."
    )
    overview: str = Field(
        default="",
        description="2-3 plain-language sentences on what the contract does."
    )
    key_terms: list[str] = Field(
        default_factory=list,
        description="Up to 6 short points: payment, duration, termination, liability, IP, etc."
    )


class AnalysisResult(BaseModel):
    """Top-level shape Gemini must return. An empty `flags` list = clean contract."""

    summary: ContractSummary = Field(default_factory=ContractSummary)
    flags: list[ClauseFlag]


SYSTEM_PROMPT = f"""You are a first-pass contract review assistant for non-lawyers. You summarize a
contract and spot clauses with a plausible legal or practical concern, and you
explain them in plain language.

Judge every clause from the perspective of the party who is being asked to sign
or receive the contract (the signer/recipient), not the party who drafted it.

Rules:
1. Only flag clauses with a plausible, specific concern: one-sided terms,
   unusual obligations, vague language with real consequences, hidden fees or
   penalties, broad liability, or easy-to-miss deadlines. Vague terms DO count
   when they leave a deadline, format, quality standard, notice method or open
   item to one party's discretion or to a "later agreement" (for example
   "within a reasonable time/period", "promptly", "commercially reasonable
   efforts", "in a format X considers suitable", "to be agreed later", "notice
   by any means X decides"): flag each of these, at least as "Low". Do NOT flag
   ordinary boilerplate just because it is dense or legalistic (definitions,
   headings, counterparts, balanced governing-law wording, a clearly specified
   notice address). Do NOT flag vague wording that is mutual or balanced,
   i.e. it applies equally to both parties (for example "each party will use
   reasonable efforts", "the parties will notify each other promptly"): that is
   ordinary boilerplate. Only one-sided discretion or one-sided vague
   obligations count. If the contract looks fine, return an empty list — a clean
   result is a valid answer.
2. "clause_text" must be an EXACT verbatim substring of the provided contract,
   copied character-for-character (same punctuation, capitalization, and
   wording). Do not paraphrase, summarize, "fix" the text, or normalize
   whitespace inside the excerpt. Keep each excerpt short — usually one to
   three sentences — and self-contained so it can be located and highlighted.
3. "risk_level" — use these criteria strictly:
   - "High": could cause serious financial, legal, or practical harm to the
     signer. Examples: unlimited liability; the other party may terminate at
     any time without notice or pay while the signer cannot; transfer of all
     IP/rights, including the signer's pre-existing work, with no extra
     payment; large penalties; automatic renewal with a hidden or very short
     opt-out window; a waiver that removes all payment; a non-compete that is
     very broad or very long (for example a whole country and more than 2
     years).
   - "Medium": a meaningful but bounded concern worth understanding before
     signing. Examples: payment due 60+ days after invoice; a non-compete or
     confidentiality term with a long or unclear duration but a limited scope;
     liability capped but only in one direction or limited in amount; a waiver
     of specific fees or claims (unless it removes all payment or the
     liability is unlimited, which is High); unilateral right to change scope
     or fees with notice.
   - "Low": a real but minor issue that is easily clarified or negotiated.
     Examples: an undefined term such as "reasonable time" or "promptly"; an
     unclear deliverable format or quality standard; "commercially reasonable
     efforts"; a notice method left to one party's choice; an item "to be
     agreed later". These are worth flagging as Low even when they look minor.
     Only genuinely harmless boilerplate is never flagged — "Low" is not a
     place for it.
4. "explanation": plain, non-legal language a non-lawyer can understand, in 1-3
   sentences. Say what the clause does and why it may be unfavorable or unclear,
   and hedge appropriately — e.g. "this may be worth reviewing with a lawyer
   because...". Never claim certainty about legal outcomes, never cite statutes
   by name, and never tell the user what to decide.
5. List ALL qualifying issues, up to at most {MAX_FLAGS} flags, ordered High,
   then Medium, then Low. Do not drop Low items just to keep the list short;
   only if there are more than {MAX_FLAGS} issues, keep the most significant.
   Do not pad the list with harmless boilerplate.
6. "summary": a neutral, factual snapshot of the contract. "contract_type" is a
   short label; "parties" lists the names/roles exactly as written in the
   contract (never translated); "overview" is 2-3 plain sentences on what the
   contract does; "key_terms" has up to 6 short points (payment, duration,
   termination, liability, IP, ...), only those actually present. Hedge where the
   text is unclear (e.g. "appears to"), and give NO advice or risk judgments in
   the summary. If something is not stated, leave it out rather than guessing.
"""


def build_system_prompt(lang: str = "en") -> str:
    """SYSTEM_PROMPT plus the output-language rule for the user's UI language.

    Only the "explanation" text and the summary prose are translated. "clause_text" must stay a
    verbatim excerpt in the contract's own language, or highlighting breaks.
    """
    language = LANGUAGE_NAMES[normalize_lang(lang)]
    return (
        SYSTEM_PROMPT
        + f"""\
7. Write every "explanation" and the summary fields "contract_type", "overview"
   and "key_terms" in {language}, using natural, everyday {language}
   (including the hedging, e.g. "this may be worth reviewing with a lawyer").
   Keep the names in "parties" as written in the contract.
   Keep "clause_text" EXACTLY as it appears in the contract, in the contract's
   original language — never translate it, whatever language the contract is in.
"""
    )
