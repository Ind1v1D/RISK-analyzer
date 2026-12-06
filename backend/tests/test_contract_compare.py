"""Regression and API tests for Contract Version Comparison."""

import time
import unittest
from io import BytesIO
from unittest import mock

from docx import Document
from fastapi.testclient import TestClient

from contract_compare import (
    clause_ref,
    compare_contracts,
    is_header_like,
    is_noise_line,
    is_noise_pair,
    risk_level,
    split_clauses,
    topic,
)
import compare_router
from limits import AnalysisQueue, RateLimiter
from main import app
from messages import msg

client = TestClient(app)


def make_docx(text: str) -> bytes:
    document = Document()
    for line in text.splitlines():
        if line.strip():
            document.add_paragraph(line)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


class CompareLogicTests(unittest.TestCase):
    def test_identical_versions_have_no_changes(self):
        result = compare_contracts("1. PAYMENT. Pay within 30 days.", "1. PAYMENT. Pay within 30 days.")
        self.assertEqual(result["verdict"], "No changes")
        self.assertEqual(result["summary"]["unchanged"], 1)

    def test_whitespace_and_line_break_changes_are_ignored(self):
        result = compare_contracts("1. PAYMENT.\nPay within 30 days.", "1. payment. Pay   within 30 days.")
        self.assertEqual(result["summary"]["modified"], 0)
        self.assertEqual(result["summary"]["unchanged"], 1)

    def test_payment_period_change_is_detected_as_riskier(self):
        result = compare_contracts("1. PAYMENT. Pay within 30 days.", "1. PAYMENT. Pay within 90 days.")
        change = result["changes"][0]
        self.assertEqual(change["status"], "modified")
        self.assertIn({"before": "30 days", "after": "90 days"}, change["key_terms"])
        self.assertEqual(result["verdict"], "Riskier")

    def test_new_non_compete_is_high_risk(self):
        result = compare_contracts("1. SERVICES. Provide design services.",
                                   "1. SERVICES. Provide design services.\n2. NON-COMPETE. Contractor agrees to a non-compete.")
        added = next(c for c in result["changes"] if c["status"] == "added")
        self.assertEqual(added["after_risk"], "High")

    def test_deleting_liability_cap_increases_risk(self):
        # Compare against a remaining clause because an empty version is rejected.
        result = compare_contracts("1. LIABILITY. Liability shall not exceed $10,000.\n2. TERM. This agreement lasts one year.",
                                   "1. TERM. This agreement lasts one year.")
        removed = next(c for c in result["changes"] if c["status"] == "removed")
        self.assertEqual(removed["risk_change"], "Protection removed")
        self.assertEqual(result["verdict"], "Riskier")

    def test_reordered_clause_is_reported_as_moved(self):
        result = compare_contracts("1. SERVICES. Design a website.\n2. PAYMENT. Pay $500.",
                                   "1. PAYMENT. Pay $500.\n2. SERVICES. Design a website.")
        self.assertEqual(result["summary"]["moved"], 1)
        self.assertEqual(result["summary"]["modified"], 0)

    def test_added_clause_at_top_keeps_existing_clauses_unchanged(self):
        result = compare_contracts("1. SERVICES. Design a website.\n2. PAYMENT. Pay $500.",
                                   "1. NEW. Add a non-compete.\n2. SERVICES. Design a website.\n3. PAYMENT. Pay $500.")
        self.assertEqual(result["summary"]["added"], 1)
        self.assertEqual(result["summary"]["unchanged"], 2)
        self.assertEqual(result["summary"]["modified"], 0)

    def test_risk_levels_include_high_medium_low_and_none(self):
        self.assertEqual(risk_level("A non-compete applies for two years."), "High")
        self.assertEqual(risk_level("Payment is due within 90 days."), "Medium")
        self.assertEqual(risk_level("The parties will use reasonable efforts."), "Low")
        self.assertIsNone(risk_level("This contract is governed by New York law."))

    def test_numbered_sample_splits_into_preamble_and_clauses(self):
        sample = "AGREEMENT\n\nThis agreement is between A and B.\n\n1. TERM. One year.\n2. PAYMENT. $100."
        self.assertEqual(len(split_clauses(sample)), 4)

    def test_unmodified_version_without_numbered_headings(self):
        result = compare_contracts("Payment is due within 30 days.\n\nThe term is one year.",
                                   "Payment is due within 30 days.\n\nThe term is one year.")
        self.assertEqual(result["summary"]["unchanged"], 2)

    def test_same_heading_with_rewritten_clause_is_modified(self):
        result = compare_contracts("1. PAYMENT. Pay on receipt.", "1. PAYMENT. Pay within 90 days after acceptance.")
        self.assertEqual(result["summary"]["modified"], 1)
        self.assertEqual(result["summary"]["added"], 0)
        self.assertEqual(result["summary"]["removed"], 0)

    def test_long_contract_comparison_is_fast(self):
        before = "\n".join(f"{i}. SECTION. Standard unchanged clause number {i}." for i in range(1, 121))
        after = before.replace("clause number 73", "amended clause number 73")
        start = time.perf_counter()
        result = compare_contracts(before, after)
        elapsed = time.perf_counter() - start
        self.assertEqual(result["summary"]["modified"], 1)
        self.assertLess(elapsed, 5)

    def test_word_diff_and_disclaimer_are_in_response(self):
        result = compare_contracts("1. PAYMENT. Pay 30 days.", "1. PAYMENT. Pay 90 days.")
        self.assertTrue(any(part["kind"] in {"removed", "added"} for part in result["changes"][0]["word_diff"]))
        self.assertIn("not legal advice", result["disclaimer"].lower())

    def test_russian_text_changes_are_detected_without_risk_classification(self):
        result = compare_contracts("1. ОПЛАТА. Оплата в течение 30 дней.",
                                   "1. ОПЛАТА. Оплата в течение 90 дней.")
        self.assertEqual(result["summary"]["modified"], 1)
        self.assertIsNone(result["changes"][0]["after_risk"])

    def test_removing_automatic_renewal_reduces_risk(self):
        result = compare_contracts("1. RENEWAL. This agreement automatically renews each year.",
                                   "1. RENEWAL. This agreement renews only by written agreement.")
        self.assertEqual(result["verdict"], "Safer")
        self.assertLess(result["risk_delta"], 0)

    def test_multiple_similar_payment_clauses_keep_their_headings(self):
        before = ("1. FIRST PAYMENT. Pay $100 on signing.\n"
                  "2. SECOND PAYMENT. Pay 40% at the milestone.\n"
                  "3. FINAL PAYMENT. Pay 30% at acceptance.")
        after = ("1. FIRST PAYMENT. Pay $100 on signing.\n"
                 "2. SECOND PAYMENT. Pay 50% at the milestone.\n"
                 "3. FINAL PAYMENT. Pay 20% at acceptance.")
        result = compare_contracts(before, after)
        modified = [c for c in result["changes"] if c["status"] == "modified"]
        self.assertEqual(len(modified), 2)
        terms = [[(t["before"], t["after"]) for t in c["key_terms"]] for c in modified]
        self.assertIn([("40%", "50%")], terms)
        self.assertIn([("30%", "20%")], terms)

    def test_each_change_has_required_fields(self):
        result = compare_contracts("1. PAYMENT. Pay in 30 days.", "1. PAYMENT. Pay in 90 days.")
        required = {"status", "before_text", "after_text", "before_risk", "after_risk",
                    "risk_change", "risk_delta", "key_terms", "word_diff"}
        self.assertTrue(all(required.issubset(change) for change in result["changes"]))

    def test_percentages_are_extracted_as_key_terms(self):
        result = compare_contracts("1. PAYMENT. Pay 40% at signing.", "1. PAYMENT. Pay 50% at signing.")
        self.assertIn({"before": "40%", "after": "50%"}, result["changes"][0]["key_terms"])

    def test_empty_file_upload_fields_are_rejected(self):
        response = client.post("/api/compare/files")
        self.assertEqual(response.status_code, 422)
        # FastAPI's validation list is replaced by one translated string (S4-05 review).
        self.assertEqual(response.json(), {"detail": msg("invalid_request", "en")})

    def test_html_like_clause_content_is_returned_as_plain_data(self):
        response = client.post("/api/compare", json={
            "v1": "1. CLAUSE. <script>alert('old')</script> term.",
            "v2": "1. CLAUSE. <script>alert('new')</script> term.",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("<script>", response.json()["changes"][0]["after_text"])


PRINT_HEADER_1 = "11/30/26, 10:31 PM ClauseCheck-report-2026-11-30"
PRINT_HEADER_2 = "11/30/26, 10:32 PM ClauseCheck-report-2026-11-30"
RU_STAMP_1 = "Создан: 30 ноября 2026 г. в 22:30 Документ: Вставленный текст"
RU_STAMP_2 = "Создан: 30 ноября 2026 г. в 22:32 Документ: Вставленный текст"
BODY = "1. PAYMENT. Client will pay within 30 days.\n\n2. TERM. One year."


class CompareNoiseTests(unittest.TestCase):
    def test_real_print_headers_are_noise_pairs(self):
        self.assertTrue(is_noise_pair(PRINT_HEADER_1, PRINT_HEADER_2))
        self.assertTrue(is_noise_pair(RU_STAMP_1, RU_STAMP_2))

    def test_page_markers_and_urls_are_noise_lines(self):
        for line in ("Page 1 of 3", "page 2", "Стр. 1 из 3", "Страница 2 из 5", "1/3", "- 4 -", "2 бет",
                     "https://clausecheck.app/report", "www.example.com", "30.11.2026, 22:30"):
            self.assertTrue(is_noise_line(line), line)
        self.assertTrue(is_noise_pair("Page 1 of 3", "Page 2 of 3"))
        self.assertTrue(is_noise_pair("Стр. 1 из 3", "Стр. 2 из 4"))

    def test_digits_with_contract_meaning_are_not_noise(self):
        self.assertFalse(is_noise_pair("Payment within 30 days", "Payment within 90 days"))
        self.assertFalse(is_noise_pair("Fee: $6,000", "Fee: $9,000"))
        self.assertFalse(is_noise_pair("Late fee 5% at 10:00", "Late fee 9% at 10:00"))
        self.assertFalse(is_noise_pair("Оплата в течение 30 дней", "Оплата в течение 90 дней"))
        # A date alone in a contract line may be a deadline: not noise.
        self.assertFalse(is_noise_pair("Effective date: 1 January 2026", "Effective date: 1 March 2026"))
        # Sentences are never treated as headers.
        self.assertFalse(is_header_like("Payment is due by 30.11.2026 at 10:00."))
        self.assertFalse(is_noise_line("Payment is due within 30 days."))

    def test_changed_print_headers_are_excluded_from_counts_and_verdict(self):
        old = f"{PRINT_HEADER_1}\n{RU_STAMP_1}\n\n{BODY}"
        new = f"{PRINT_HEADER_2}\n{RU_STAMP_2}\n\n{BODY}"
        result = compare_contracts(old, new)
        self.assertEqual(result["verdict"], "No changes")
        self.assertEqual(result["summary"]["modified"], 0)
        self.assertEqual(result["conclusion"]["noise_count"], 2)
        self.assertEqual(result["conclusion"]["counts"], {"added": 0, "removed": 0, "modified": 0, "moved": 0})
        self.assertEqual(result["conclusion"]["highlights"], [])
        noise = [c for c in result["changes"] if c["status"] == "noise"]
        self.assertEqual(len(noise), 2)
        self.assertTrue(all(c["risk_delta"] == 0 and c["explain"] == [] for c in noise))

    def test_page_marker_inside_a_clause_does_not_modify_the_clause(self):
        old = "1. PAYMENT. Client will pay\nPage 1 of 2\nwithin 30 days.\n2. TERM. One year."
        new = "1. PAYMENT. Client will pay\nPage 1 of 3\nwithin 30 days.\n2. TERM. One year."
        result = compare_contracts(old, new)
        self.assertEqual(result["verdict"], "No changes")
        self.assertEqual(result["summary"]["unchanged"], 2)
        self.assertEqual(result["summary"]["noise"], 1)

    def test_added_page_marker_is_noise_but_real_change_still_counts(self):
        old = BODY
        new = BODY.replace("30 days", "90 days") + "\n\nPage 2 of 2"
        result = compare_contracts(old, new)
        self.assertEqual(result["conclusion"]["noise_count"], 1)
        self.assertEqual(result["conclusion"]["counts"]["added"], 0)
        self.assertEqual(result["conclusion"]["counts"]["modified"], 1)
        self.assertEqual(result["verdict"], "Riskier")

    def test_money_change_in_short_line_is_a_real_change(self):
        result = compare_contracts("Total fee: $6,000", "Total fee: $9,000")
        self.assertEqual(result["summary"]["modified"], 1)
        self.assertEqual(result["conclusion"]["noise_count"], 0)

    def test_only_noise_differs(self):
        result = compare_contracts(f"{PRINT_HEADER_1}\n\n{BODY}\n\nPage 1 of 2",
                                   f"{PRINT_HEADER_2}\n\n{BODY}\n\nPage 1 of 3")
        self.assertEqual(result["verdict"], "No changes")
        self.assertEqual(result["conclusion"]["noise_count"], 2)
        self.assertEqual(result["conclusion"]["topics_changed"], [])

    def test_identical_documents(self):
        result = compare_contracts(BODY, BODY)
        self.assertEqual(result["verdict"], "No changes")
        self.assertEqual(result["conclusion"]["noise_count"], 0)
        self.assertEqual(result["conclusion"]["unchanged"], 2)
        self.assertEqual(result["conclusion"]["highlights"], [])


class CompareExplainTests(unittest.TestCase):
    def test_clause_ref_number_title_and_fallback(self):
        self.assertEqual(clause_ref("5. PAYMENT. Client pays."), {"number": "5", "title": "PAYMENT"})
        self.assertEqual(clause_ref("5. Payment terms: net 30."), {"number": "5", "title": "Payment terms"})
        self.assertEqual(clause_ref("1. ОПЛАТА. Оплата в течение 30 дней."), {"number": "1", "title": "ОПЛАТА"})
        self.assertEqual(
            clause_ref("The client will pay the contractor for all accepted work within a month."),
            {"number": "", "title": "The client will pay the contractor for all…"},
        )

    def test_topics(self):
        cases = {
            "1. PAYMENT. Pay within 30 days.": "payment",
            "2. TERMINATION. Either party may end this agreement.": "termination",
            "3. LIABILITY. Liability shall not exceed $10,000.": "liability",
            "4. NON-COMPETE. Contractor agrees to a non-compete.": "non_compete",
            "5. INTELLECTUAL PROPERTY. All work belongs to Client.": "ip",
            "6. CONFIDENTIALITY. Keep secrets.": "confidentiality",
            "7. RENEWAL. This agreement automatically renews.": "renewal",
            "8. LATE FEES. A late fee of 2% applies.": "fees",
            "9. REVISIONS. Two rounds of revisions.": "revisions",
            "10. GOVERNING LAW. Laws of Delaware apply.": "governing_law",
            "11. NOTICES. Notices are sent by email.": "other",
            "1. ОПЛАТА. Оплата в течение 30 дней.": "payment",
        }
        for text, expected in cases.items():
            self.assertEqual(topic("", text), expected, text)

    def test_title_wins_over_body_for_topic(self):
        self.assertEqual(topic("", "4. CANCELLATION. Contractor waives all fees and payment."), "termination")

    def test_term_changed_explanation(self):
        change = compare_contracts("1. PAYMENT. Pay within thirty (30) days.",
                                   "1. PAYMENT. Pay within ninety (90) days.")["changes"][0]
        self.assertEqual(change["clause_ref"], {"number": "1", "title": "PAYMENT"})
        self.assertEqual(change["topic"], "payment")
        # A longer payment period in a payment clause is direction-aware.
        self.assertIn({"key": "payment_later", "params": {"before": "30 days", "after": "90 days"}}, change["explain"])
        self.assertIn({"key": "risk_up", "params": {"from": "None", "to": "Medium"}}, change["explain"])
        self.assertEqual(change["risk_delta"], 2)  # not counted twice
        self.assertEqual(change["importance"], "medium")

    def test_plain_term_change_outside_direction_topics(self):
        change = compare_contracts("1. SERVICES. Deliver within 10 days.",
                                   "1. SERVICES. Deliver within 20 days.")["changes"][0]
        self.assertEqual(change["explain"], [{"key": "term_changed", "params": {"before": "10 days", "after": "20 days"}}])
        self.assertEqual(change["risk_delta"], 0)


class CompareDirectionTests(unittest.TestCase):
    HIGH = " Acceptance is at Client's sole and absolute discretion."  # keeps the clause High either way

    def test_later_payment_is_riskier_even_when_level_is_already_high(self):
        result = compare_contracts("3. COMPENSATION. Client will pay within thirty (30) days." + self.HIGH,
                                   "3. COMPENSATION. Client will pay within ninety (90) days." + self.HIGH)
        change = result["changes"][0]
        self.assertEqual((change["before_risk"], change["after_risk"]), ("High", "High"))
        self.assertEqual(change["explain"], [{"key": "payment_later", "params": {"before": "30 days", "after": "90 days"}}])
        self.assertEqual(change["risk_delta"], 2)
        self.assertEqual(change["risk_change"], "Risk increased")
        self.assertEqual(change["importance"], "high")  # riskier and the clause is High
        self.assertEqual(result["verdict"], "Riskier")
        self.assertEqual(result["conclusion"]["riskier"], 1)

    def test_sooner_payment_is_safer(self):
        result = compare_contracts("1. PAYMENT. Client pays within 45 days." + self.HIGH,
                                   "1. PAYMENT. Client pays within 15 days." + self.HIGH)
        change = result["changes"][0]
        self.assertEqual(change["explain"][0]["key"], "payment_sooner")
        self.assertEqual(change["risk_delta"], -2)
        self.assertIn(change["importance"], ("medium", "high"))
        self.assertEqual(result["verdict"], "Safer")
        self.assertEqual(result["conclusion"]["safer"], 1)

    def test_russian_payment_period(self):
        change = compare_contracts("1. ОПЛАТА. Оплата в течение 30 дней.",
                                   "1. ОПЛАТА. Оплата в течение 90 дней.")["changes"][0]
        self.assertEqual(change["explain"][0], {"key": "payment_later", "params": {"before": "30 дней", "after": "90 дней"}})
        self.assertEqual(change["risk_delta"], 2)

    def test_longer_non_compete_is_riskier_and_shorter_is_safer(self):
        longer = compare_contracts("9. NON-COMPETE. For one (1) year Contractor shall not compete.",
                                   "9. NON-COMPETE. For two (2) years Contractor shall not compete.")["changes"][0]
        self.assertEqual(longer["explain"][0], {"key": "restriction_longer", "params": {"before": "1 year", "after": "2 years"}})
        self.assertEqual(longer["risk_delta"], 2)
        shorter = compare_contracts("9. NON-COMPETE. For 24 months Contractor shall not compete.",
                                    "9. NON-COMPETE. For 6 months Contractor shall not compete.")["changes"][0]
        self.assertEqual(shorter["explain"][0]["key"], "restriction_shorter")
        self.assertEqual(shorter["risk_delta"], -2)

    def test_different_units_are_not_compared(self):
        change = compare_contracts("1. PAYMENT. Pay within 2 months." + self.HIGH,
                                   "1. PAYMENT. Pay within 30 days." + self.HIGH)["changes"][0]
        self.assertEqual(change["explain"][0]["key"], "term_changed")
        self.assertEqual(change["risk_delta"], 0)

    def test_money_is_not_a_duration(self):
        change = compare_contracts("1. PAYMENT. Fee of $6,000." + self.HIGH,
                                   "1. PAYMENT. Fee of $9,000." + self.HIGH)["changes"][0]
        self.assertEqual(change["explain"][0], {"key": "term_changed", "params": {"before": "$6,000", "after": "$9,000"}})
        self.assertEqual(change["risk_delta"], 0)

    def test_term_directions_helper(self):
        from contract_compare import term_directions
        self.assertEqual(term_directions("payment", [{"before": "—", "after": "90 days"}]), [])
        self.assertEqual(term_directions("other", [{"before": "30 days", "after": "90 days"}]), [])
        self.assertEqual(term_directions("payment", [{"before": "10 business days", "after": "20 days"}]), [])
        self.assertEqual(term_directions("payment", [{"before": "1 week", "after": "3 weeks"}])[0]["key"], "payment_later")

    def test_risk_down_explanation(self):
        change = compare_contracts("1. RENEWAL. This agreement automatically renews each year.",
                                   "1. RENEWAL. This agreement renews only by written agreement.")["changes"][0]
        self.assertIn({"key": "risk_down", "params": {"from": "Medium", "to": "None"}}, change["explain"])

    def test_risky_clause_added_and_removed(self):
        added = compare_contracts("1. SERVICES. Design.", "1. SERVICES. Design.\n2. NON-COMPETE. A non-compete applies.")
        item = next(c for c in added["changes"] if c["status"] == "added")
        self.assertEqual(item["explain"], [{"key": "risky_clause_added", "params": {"level": "High"}}])
        self.assertEqual(item["importance"], "high")
        removed = compare_contracts("1. SERVICES. Design.\n2. NON-COMPETE. A non-compete applies.", "1. SERVICES. Design.")
        item = next(c for c in removed["changes"] if c["status"] == "removed")
        self.assertEqual(item["explain"], [{"key": "risky_clause_removed", "params": {"level": "High"}}])
        self.assertEqual(removed["verdict"], "Safer")

    def test_plain_clause_added(self):
        result = compare_contracts("1. SERVICES. Design.", "1. SERVICES. Design.\n2. NOTICES. Notices go by email.")
        item = next(c for c in result["changes"] if c["status"] == "added")
        self.assertEqual(item["explain"], [{"key": "clause_added", "params": {}}])
        self.assertEqual(item["importance"], "medium")

    def test_protection_removed(self):
        result = compare_contracts("1. LIABILITY. Liability shall not exceed $10,000.\n2. TERM. One year.",
                                   "1. TERM. One year.")
        item = next(c for c in result["changes"] if c["status"] == "removed")
        self.assertEqual(item["explain"], [{"key": "protection_removed", "params": {}}])
        self.assertEqual(item["importance"], "high")
        self.assertEqual(result["conclusion"]["protections_removed"], 1)

    def test_protection_removed_by_rewording(self):
        result = compare_contracts("1. LIABILITY. Liability shall not exceed $10,000.",
                                   "1. LIABILITY. Contractor is responsible for all losses.")
        change = result["changes"][0]
        self.assertEqual(change["risk_change"], "Protection removed")
        self.assertEqual(change["explain"][0], {"key": "protection_removed", "params": {}})
        self.assertEqual(result["verdict"], "Riskier")

    def test_wording_changed_fallback(self):
        change = compare_contracts("1. SERVICES. Contractor designs the site.",
                                   "1. SERVICES. Contractor designs and builds the site.")["changes"][0]
        self.assertEqual(change["explain"], [{"key": "wording_changed", "params": {}}])
        self.assertEqual(change["importance"], "low")

    def test_moved_explanation(self):
        result = compare_contracts("1. SERVICES. Design a website.\n2. PAYMENT. Pay $500.",
                                   "1. PAYMENT. Pay $500.\n2. SERVICES. Design a website.")
        moved = next(c for c in result["changes"] if c["status"] == "moved")
        self.assertEqual(moved["explain"][0]["key"], "moved")
        params = moved["explain"][0]["params"]
        self.assertEqual(set(params), {"from_ref", "to_ref"})
        self.assertNotEqual(params["from_ref"], params["to_ref"])

    def test_changes_sorted_by_importance_then_document_order(self):
        old = ("1. SERVICES. Contractor designs the site.\n"
               "2. PAYMENT. Pay within 30 days.\n"
               "3. LIABILITY. Liability shall not exceed $10,000.\n"
               "4. TERM. One year.")
        new = ("1. SERVICES. Contractor designs and builds the site.\n"
               "2. PAYMENT. Pay within 90 days.\n"
               "3. TERM. One year.\n"
               "4. NON-COMPETE. A non-compete applies.")
        result = compare_contracts(old, new)
        real = [c for c in result["changes"] if c["status"] not in ("unchanged", "noise")]
        self.assertEqual([c["importance"] for c in real], ["high", "high", "medium", "low"])
        # Within "high", document order: the removed cap (after clause 2) before the new clause 4.
        self.assertEqual([c["status"] for c in real[:2]], ["removed", "added"])
        self.assertLess(real[0]["order"], real[1]["order"])
        self.assertEqual(result["changes"][:len(real)], real)  # real changes first
        self.assertEqual(result["conclusion"]["highlights"], [0, 1, 2])

    def test_conclusion_fields(self):
        old = "1. PAYMENT. Pay within 30 days.\n2. LIABILITY. Liability shall not exceed $10,000.\n3. TERM. One year."
        new = "1. PAYMENT. Pay within 90 days.\n2. TERM. One year.\n3. RENEWAL. This agreement renews automatically."
        conclusion = compare_contracts(old, new)["conclusion"]
        self.assertEqual(conclusion["verdict"], "Riskier")
        self.assertEqual(conclusion["counts"], {"added": 1, "removed": 1, "modified": 1, "moved": 0})
        self.assertEqual(conclusion["noise_count"], 0)
        self.assertEqual(conclusion["protections_removed"], 1)
        self.assertEqual(conclusion["riskier"], 1)  # the 90-day term; the new renewal clause is not flagged
        self.assertEqual(sorted(conclusion["topics_changed"]), ["liability", "payment", "renewal"])
        self.assertEqual(len(conclusion["highlights"]), 3)

    def test_positions_point_into_new_text(self):
        old = "1. SERVICES. Design.\n2. LIABILITY. Liability shall not exceed $10,000.\n3. TERM. One year."
        new = "1. SERVICES. Design and build.\n2. TERM. One year."
        result = compare_contracts(old, new)
        modified = next(c for c in result["changes"] if c["status"] == "modified")
        self.assertEqual(result["new_text"][modified["after_start"]:modified["after_end"]], modified["after_text"])
        removed = next(c for c in result["changes"] if c["status"] == "removed")
        self.assertIsNone(removed["after_start"])
        self.assertEqual(removed["anchor"], modified["after_end"])  # where the cap used to be

    def test_sample_files_show_every_status(self):
        from pathlib import Path
        samples = Path(__file__).resolve().parents[2] / "samples"
        result = compare_contracts((samples / "compare-v1.txt").read_text(encoding="utf-8"),
                                   (samples / "compare-v2.txt").read_text(encoding="utf-8"))
        statuses = {c["status"] for c in result["changes"]}
        self.assertTrue({"added", "removed", "modified", "moved", "unchanged", "noise"}.issubset(statuses))
        self.assertEqual(result["verdict"], "Riskier")
        keys = {item["key"] for c in result["changes"] for item in c["explain"]}
        self.assertTrue({"protection_removed", "risky_clause_added", "payment_later", "moved", "wording_changed"} <= keys)
        payment = next(c for c in result["changes"] if c["topic"] == "payment")
        self.assertEqual(payment["risk_delta"], 2)  # 30 -> 90 days in an already-High clause
        self.assertEqual(result["conclusion"]["riskier"], 2)


SHORT_V1 = """11/30/26, 10:31 PM    ClauseCheck — Freelance agreement (draft)

INDEPENDENT CONTRACTOR AGREEMENT

1. SERVICES. Contractor will design and develop the Client's marketing website.

2. TERM. Client may terminate this Agreement at any time, for any reason or no reason, upon written notice.

3. COMPENSATION. Client will pay Contractor a total fee of $6,000, payable within thirty (30) days following Client's acceptance. Acceptance shall be determined by Client in Client's sole and absolute discretion.

4. CONFIDENTIALITY. Contractor shall keep secret and confidential all information of Client.

Page 1 of 2

5. EXPENSES. Contractor shall bear all costs of performing the services.

6. LIMITATION OF LIABILITY. Contractor's total liability under this Agreement shall not exceed the total fees actually paid to Contractor.

7. ENTIRE AGREEMENT. This Agreement constitutes the entire agreement between the parties.
"""

SHORT_V2 = """11/30/26, 10:32 PM    ClauseCheck — Freelance agreement (draft)

INDEPENDENT CONTRACTOR AGREEMENT

1. SERVICES. Contractor will design and develop the Client's marketing website.

2. EXPENSES. Contractor shall bear all costs of performing the services.

3. TERM. Client may terminate this Agreement at any time, for any reason or no reason, upon written notice.

4. COMPENSATION. Client will pay Contractor a total fee of $6,000, payable within ninety (90) days following Client's acceptance. Acceptance shall be determined by Client in Client's sole and absolute discretion.

5. CONFIDENTIALITY. Contractor shall keep confidential all information that Client shares with Contractor.

Page 1 of 3

6. NON-COMPETE. For two (2) years following completion of the services, Contractor shall not perform website design services for any business located anywhere in the United States.

7. ENTIRE AGREEMENT. This Agreement constitutes the entire agreement between the parties.
"""


class ComparePairingTests(unittest.TestCase):
    def by_title(self, result):
        return {c["clause_ref"]["title"]: c for c in result["changes"]}

    def test_short_renumbered_contract_regression(self):
        # Inserting EXPENSES as clause 2 renumbers everything after it. Equal
        # numbers must not pair different clauses (old 3/4/6 vs new 3/4/6).
        result = compare_contracts(SHORT_V1, SHORT_V2)
        changes = self.by_title(result)
        self.assertEqual(changes["COMPENSATION"]["status"], "modified")
        self.assertEqual(changes["COMPENSATION"]["explain"],
                         [{"key": "payment_later", "params": {"before": "30 days", "after": "90 days"}}])
        self.assertEqual(changes["TERM"]["status"], "unchanged")
        self.assertEqual(changes["EXPENSES"]["status"], "moved")
        self.assertEqual(changes["EXPENSES"]["explain"][0]["params"], {"from_ref": "5", "to_ref": "2"})
        self.assertEqual(changes["CONFIDENTIALITY"]["status"], "modified")
        self.assertEqual(changes["CONFIDENTIALITY"]["explain"], [{"key": "wording_changed", "params": {}}])
        self.assertEqual(changes["LIMITATION OF LIABILITY"]["status"], "removed")
        self.assertEqual(changes["LIMITATION OF LIABILITY"]["explain"], [{"key": "protection_removed", "params": {}}])
        self.assertEqual(changes["NON-COMPETE"]["status"], "added")
        self.assertEqual(changes["NON-COMPETE"]["explain"],
                         [{"key": "risky_clause_added", "params": {"level": "High"}}])
        conclusion = result["conclusion"]
        self.assertEqual(conclusion["counts"], {"added": 1, "removed": 1, "modified": 2, "moved": 1})
        self.assertEqual(conclusion["noise_count"], 2)
        self.assertEqual((conclusion["riskier"], conclusion["safer"], conclusion["protections_removed"]), (2, 0, 1))
        self.assertEqual(result["verdict"], "Riskier")

    def test_same_number_with_different_titles_is_not_paired(self):
        result = compare_contracts("1. SERVICES. Design.\n2. LIABILITY. Liability shall not exceed $10,000.",
                                   "1. SERVICES. Design.\n2. NON-COMPETE. A non-compete applies for 2 years.")
        statuses = {c["clause_ref"]["title"]: c["status"] for c in result["changes"]}
        self.assertEqual(statuses["LIABILITY"], "removed")
        self.assertEqual(statuses["NON-COMPETE"], "added")

    def test_same_title_pairs_across_numbers(self):
        result = compare_contracts("1. A. One.\n2. PAYMENT. Pay within 30 days.",
                                   "1. A. One.\n2. B. Two.\n3. PAYMENT. Pay in full within 30 days.")
        payment = next(c for c in result["changes"] if c["clause_ref"]["title"] == "PAYMENT")
        self.assertEqual(payment["status"], "modified")

    def test_similar_titles_still_pair_by_number(self):
        result = compare_contracts("2. PAYMENT. Pay on receipt.", "2. PAYMENT TERMS. Pay within 90 days after acceptance.")
        self.assertEqual(result["summary"]["modified"], 1)

    def test_renumbering_alone_is_unchanged(self):
        result = compare_contracts("1. TERM. One year.\n2. PAYMENT. Pay $500.\n3. LAW. Delaware.",
                                   "4. TERM. One year.\n5. PAYMENT. Pay $500.\n6. LAW. Delaware.")
        self.assertEqual(result["verdict"], "No changes")
        self.assertEqual(result["summary"]["unchanged"], 3)

    def test_trailing_punctuation_is_stripped_from_key_terms(self):
        change = compare_contracts("1. FEE. A fee of $6,000, payable within 30 days.",
                                   "1. FEE. A fee of $9,000; payable within 45 days.")["changes"][0]
        self.assertEqual(change["key_terms"], [{"before": "$6,000", "after": "$9,000"},
                                               {"before": "30 days", "after": "45 days"}])
        self.assertEqual(change["explain"][0]["params"], {"before": "$6,000", "after": "$9,000"})


class CompareObligationNoiseTests(unittest.TestCase):
    """Review S4-07: real obligation changes must never be hidden as noise."""

    BASE = "1. PAYMENT. Client pays the invoice.\n{line}\n2. TERM. This agreement lasts one year."

    def assert_real_change(self, old, new):
        result = compare_contracts(old, new)
        self.assertEqual(result["conclusion"]["noise_count"], 0)
        self.assertEqual(result["summary"]["modified"], 1)
        self.assertNotEqual(result["verdict"], "No changes")

    def test_deadline_date_change_with_time_is_real(self):
        self.assert_real_change(self.BASE.format(line="Payment is due by 5:00 PM on 15 December 2026"),
                                self.BASE.format(line="Payment is due by 5:00 PM on 15 January 2027"))

    def test_numeric_delivery_date_with_time_is_real(self):
        self.assert_real_change("1. DELIVERY\nGoods delivered by 10:00 on 01.12.2026\n2. TERM. One year.",
                                "1. DELIVERY\nGoods delivered by 10:00 on 01.03.2027\n2. TERM. One year.")

    def test_page_reference_in_numbered_clause_first_line_is_real(self):
        old = "4. FEES. Fees are listed in Schedule B on page 3\nand are payable monthly."
        new = "4. FEES. Fees are listed in Schedule B on page 7\nand are payable monthly."
        self.assertEqual(len(split_clauses(old)), 1)  # the numbered line is not pulled out
        self.assert_real_change(old, new)

    def test_time_only_obligation_change_is_real(self):
        self.assert_real_change(self.BASE.format(line="Payment is due by 5:00 PM"),
                                self.BASE.format(line="Payment is due by 6:00 PM"))
        self.assertFalse(is_noise_pair("Оплата не позднее 18:00", "Оплата не позднее 19:00"))
        self.assertFalse(is_noise_pair("Төлем мерзімі 10:00", "Төлем мерзімі 12:00"))

    def test_dates_are_kept_in_lines_with_words(self):
        # A stand-alone date (no clock time next to it) is kept: not noise.
        self.assertFalse(is_noise_pair("Draft of 15 December 2026, page 2", "Draft of 15 January 2027, page 2"))
        self.assertFalse(is_noise_pair("Report 10:31 PM, deadline 15 December 2026",
                                       "Report 10:31 PM, deadline 15 January 2027"))
        # A dated file name without a timestamp in the line is kept too.
        self.assertFalse(is_noise_pair("Report export_2026-11-30 page 2", "Report export_2026-12-01 page 2"))
        # A pure timestamp line may still ignore its date.
        self.assertTrue(is_noise_pair("30.11.2026, 22:30", "01.12.2026, 09:15"))

    def test_print_headers_from_different_days_are_noise(self):
        self.assertTrue(is_noise_pair(
            "11/30/26, 10:31 PM ClauseCheck-report-2026-11-30", "12/01/26, 09:15 AM ClauseCheck-report-2026-12-01"))
        self.assertTrue(is_noise_pair(
            "Создан: 30 ноября 2026 г. в 22:30 Документ: Вставленный текст",
            "Создан: 1 декабря 2026 г. в 09:15 Документ: Вставленный текст"))
        self.assertTrue(is_noise_pair("Printed 2026-11-30T10:31 export_2026-11-30",
                                      "Printed 2026-12-01T09:15 export_2026-12-01"))
        self.assertTrue(is_noise_pair("Printed by Chrome 10:31 PM page 1 of 3", "Printed by Chrome 11:02 PM page 1 of 3"))
        result = compare_contracts(
            "11/30/26, 10:31 PM ClauseCheck-report-2026-11-30\n\n" + BODY,
            "12/01/26, 09:15 AM ClauseCheck-report-2026-12-01\n\n" + BODY)
        self.assertEqual(result["verdict"], "No changes")
        self.assertEqual(result["conclusion"]["noise_count"], 1)

    def test_effective_dates_with_a_time_are_real_changes(self):
        self.assertFalse(is_noise_pair("Effective 15 December 2026 10:00 AM", "Effective 15 January 2027 10:00 AM"))
        self.assertFalse(is_noise_pair("Вступает в силу 15 декабря 2026 г. в 10:00",
                                       "Вступает в силу 15 января 2027 г. в 10:00"))
        self.assertFalse(is_noise_pair("Күшіне енеді 15.12.2026 10:00", "Күшіне енеді 15.01.2027 10:00"))
        old = "1. PAYMENT. Client pays the invoice.\nPayment is due by 5:00 PM on 15 December 2026\n2. TERM. One year."
        new = old.replace("15 December 2026", "15 January 2027")
        result = compare_contracts(old, new)
        self.assertEqual(result["summary"]["modified"], 1)
        self.assertEqual(result["conclusion"]["noise_count"], 0)

    def test_bare_page_marker_after_numbered_text_still_noise(self):
        self.assertTrue(is_noise_line("3 of 12"))
        self.assertTrue(is_header_like("3 of 12"))
        self.assertFalse(is_header_like("4. FEES. Fees are listed on page 3"))

    def test_original_real_headers_are_still_noise(self):
        self.assertTrue(is_noise_pair(PRINT_HEADER_1, PRINT_HEADER_2))
        self.assertTrue(is_noise_pair(RU_STAMP_1, RU_STAMP_2))
        self.assertTrue(is_noise_pair("Page 1 of 3", "Page 2 of 3"))
        self.assertTrue(is_noise_pair("Стр. 1 из 3", "Стр. 2 из 4"))


class ComparePairingBoundTests(unittest.TestCase):
    def test_many_clauses_with_the_same_number_and_different_titles_are_fast(self):
        import random

        rng = random.Random(7)

        def doc():
            letters = "abcdefghijklmnopqrstuvwxyz"
            return "\n".join(
                "1. " + "".join(rng.choice(letters) for _ in range(12)).upper() + ". body text here"
                for _ in range(1000)
            )

        started = time.perf_counter()
        result = compare_contracts(doc(), doc())
        # Idle about 1.9 s; the bound only catches the old ~22 s quadratic path.
        self.assertLess(time.perf_counter() - started, 5)
        self.assertEqual(len(result["changes"]), result["summary"]["modified"] * 1 + sum(
            result["summary"][k] for k in ("added", "removed", "moved", "unchanged", "noise")))


class CompareApiTests(unittest.TestCase):
    def setUp(self):
        # Compare shares the per-client limiter with /api/analyze; use a roomy one here.
        patcher = mock.patch.object(compare_router, "rate_limiter", RateLimiter(1000, 10000))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_rate_limit_applies_to_compare(self):
        with mock.patch.object(compare_router, "rate_limiter", RateLimiter(1, 1000)):
            body = {"v1": "1. PAYMENT. 30 days.", "v2": "1. PAYMENT. 90 days."}
            self.assertEqual(client.post("/api/compare", json=body).status_code, 200)
            second = client.post("/api/compare", json=body)
        self.assertEqual(second.status_code, 429)
        self.assertIn("Retry-After", second.headers)

    def test_post_compare_returns_summary_changes_and_disclaimer(self):
        response = client.post("/api/compare", json={"v1": "1. PAYMENT. 30 days.", "v2": "1. PAYMENT. 90 days."})
        self.assertEqual(response.status_code, 200)
        self.assertTrue({"summary", "changes", "disclaimer"}.issubset(response.json()))

    def test_empty_version_returns_422(self):
        response = client.post("/api/compare", json={"v1": "", "v2": "1. TERM. One year."})
        self.assertEqual(response.status_code, 422)

    def test_version_over_limit_returns_413(self):
        response = client.post("/api/compare", json={"v1": "x" * 200_001, "v2": "valid text"})
        self.assertEqual(response.status_code, 413)

    def test_two_docx_files_can_be_compared(self):
        older = make_docx("1. PAYMENT. The client must pay the approved invoice within 30 days after receiving the final deliverable.")
        newer = make_docx("1. PAYMENT. The client must pay the approved invoice within 90 days after receiving the final deliverable.")
        response = client.post("/api/compare/files", files={
            "v1": ("old.docx", older, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            "v2": ("new.docx", newer, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["verdict"], "Riskier")

    def test_unsupported_file_returns_415(self):
        response = client.post("/api/compare/files", files={
            "v1": ("old.exe", b"old", "application/octet-stream"),
            "v2": ("new.txt", b"This is a sufficiently long legal clause for extraction.", "text/plain"),
        })
        self.assertEqual(response.status_code, 415)

    def test_file_over_10mb_returns_413(self):
        response = client.post("/api/compare/files", files={
            "v1": ("old.txt", b"x" * (10 * 1024 * 1024 + 1), "text/plain"),
            "v2": ("new.txt", b"This is a sufficiently long legal clause for extraction.", "text/plain"),
        })
        self.assertEqual(response.status_code, 413)

    def test_oversized_json_body_is_rejected_early_with_413(self):
        big = '{"v1": "' + "a" * (2 * 1024 * 1024 + 600 * 1024) + '", "v2": "x"}'
        response = client.post(
            "/api/compare", content=big, headers={"Content-Type": "application/json"}
        )
        self.assertEqual(response.status_code, 413)

    def test_too_many_clauses_returns_translated_413(self):
        many = "\n\n".join(f"clause number {i}" for i in range(1001))
        response = client.post("/api/compare?lang=ru", json={"v1": many, "v2": "one clause"})
        self.assertEqual(response.status_code, 413)
        self.assertIn("пункт", response.json()["detail"])

    def test_validation_errors_follow_lang(self):
        response = client.post("/api/compare?lang=ru", json={"v1": "", "v2": "x"})
        self.assertEqual(response.status_code, 422)
        self.assertIn("версии", response.json()["detail"])

    def test_busy_queue_returns_503_with_retry_after(self):
        busy = AnalysisQueue(1, 0.01)
        with busy, mock.patch.object(compare_router, "analysis_queue", busy):
            response = client.post("/api/compare", json={"v1": "1. A. one", "v2": "1. A. two"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.headers["Retry-After"], "30")


class CompareWorkBoundTests(unittest.TestCase):
    def test_large_random_documents_finish_quickly(self):
        import random

        rng = random.Random(1)

        def doc(n, size):
            return "\n\n".join(
                "".join(rng.choice("abcdefgh ") for _ in range(size)) for _ in range(n)
            )

        old, new = doc(800, 250), doc(800, 250)  # ~200k chars each
        started = time.perf_counter()
        result = compare_contracts(old, new)
        self.assertLess(time.perf_counter() - started, 5)
        self.assertEqual(result["summary"]["unchanged"], 0)

    def test_huge_single_clause_is_bounded_and_not_diffed_word_by_word(self):
        old = " ".join(f"w{i}" for i in range(6000))
        new = old + " extra"
        started = time.perf_counter()
        result = compare_contracts(old, new)
        self.assertLess(time.perf_counter() - started, 5)
        # Too big to align by similarity: reported as whole-clause removed + added.
        self.assertEqual({c["status"] for c in result["changes"]}, {"removed", "added"})
        for change in result["changes"]:
            self.assertEqual(len(change["word_diff"]), 1)


    def test_risk_regexes_do_not_backtrack_quadratically(self):
        for text in ("waive " * 33000, "indemnify " * 20000, "ninety " + " " * 100000):
            started = time.perf_counter()
            risk_level(text)
            self.assertLess(time.perf_counter() - started, 2, text[:12])

    def test_many_large_numbered_clauses_respect_diff_budget(self):
        rng = __import__("random").Random(2)
        vocab = ["alpha", "beta", "gamma", "delta", "eps", "zeta"]

        def doc():
            return "\n".join(
                f"{i}. " + " ".join(rng.choice(vocab) for _ in range(1600)) for i in range(1, 21)
            )

        started = time.perf_counter()
        compare_contracts(doc(), doc())
        self.assertLess(time.perf_counter() - started, 3)

    def test_moderate_reworded_unnumbered_document_still_pairs_modified(self):
        rng = __import__("random").Random(3)
        words = "the party shall pay provider within days of invoice and may terminate agreement upon notice client services".split()
        paras = [" ".join(rng.choice(words) for _ in range(70)) for _ in range(30)]
        edited = [p.replace("shall", "must", 1) if i % 2 else p for i, p in enumerate(paras)]
        result = compare_contracts("\n\n".join(paras), "\n\n".join(edited))
        self.assertGreaterEqual(result["summary"]["modified"], 8)
        self.assertEqual(result["summary"]["unchanged"], 16)

    def test_compare_disclaimer_is_not_claiming_ai(self):
        result = compare_contracts("1. A. one", "1. A. two")
        self.assertNotIn("AI", result["disclaimer"])


if __name__ == "__main__":
    unittest.main()
