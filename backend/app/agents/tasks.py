"""
SmartVerify Multi-Agent Task Definitions
──────────────────────────────────────────
Defines the sequential tasks executed by the loan verification crew.
Each task is assigned to one agent and (where relevant) consumes the
output of previous tasks via CrewAI's `context` mechanism, giving the
crew a clear, auditable chain of reasoning:

    analyse_documents
        → extract_information
            → verify_application
                → detect_fraud
                    → compile_report
"""

import json
from crewai import Task


def build_tasks(agents: dict, run_context: dict) -> list:
    """
    Build the ordered list of CrewAI tasks for a verification run.

    `run_context` is a dict with keys:
        application_id   (int)
        applicant_name   (str)
        loan_amount      (float)
        documents        (list[dict]) — each {id, document_type, file_path, original_name}
    """
    application_id = run_context["application_id"]
    applicant_name = run_context.get("applicant_name") or "Unknown Applicant"
    loan_amount    = run_context["loan_amount"]
    documents      = run_context["documents"]

    doc_list_str = "\n".join(
        f"- doc_id={d['id']}, declared_type={d['document_type']}, "
        f"file_path={d['file_path']}, filename={d.get('original_name', '')}"
        for d in documents
    ) or "(no documents uploaded)"

    doc_dicts_json = json.dumps(
        [{"document_type": d["document_type"]} for d in documents]
    )

    # ── Task 1: Document Analysis (OCR + classification) ─────────────────
    analyse_documents = Task(
        description=(
            f"Application #{application_id} for {applicant_name} "
            f"(requested loan amount: ₹{loan_amount}) has the following "
            f"uploaded documents:\n{doc_list_str}\n\n"
            "For EACH document:\n"
            "1. Call the document_ocr_tool with its file_path to extract raw text.\n"
            "2. Call the document_classification_tool with that text (and the "
            "filename) to determine the document's type and confidence.\n\n"
            "Produce a single JSON object with this exact shape:\n"
            "{\n"
            '  "documents": [\n'
            '    {"doc_id": <int>, "declared_type": "<str>", '
            '"ocr_text": "<str>", "classified_type": "<str>", '
            '"classification_confidence": <float>}\n'
            "    , ... one entry per document\n"
            "  ],\n"
            '  "combined_text": "<all ocr_text values concatenated with spaces>"\n'
            "}\n"
            "Return ONLY this JSON object, with no extra commentary."
        ),
        expected_output=(
            "A single JSON object with 'documents' (list) and 'combined_text' "
            "(string) keys as specified."
        ),
        agent=agents["document_analyst"],
    )

    # ── Task 2: Information Extraction ────────────────────────────────────
    extract_information = Task(
        description=(
            "Using the 'combined_text' field from the previous task's JSON "
            "output, call the information_extraction_tool to extract the "
            "applicant's structured profile (applicant_name, address, "
            "aadhaar_number, pan_number, employer_name, monthly_income, "
            "bank_account, loan_amount, dob, phone).\n\n"
            f"If the extracted applicant_name is missing or empty, use "
            f"'{applicant_name}' as the applicant_name instead.\n"
            f"If the extracted loan_amount is missing or empty, use "
            f"{loan_amount} as the loan_amount instead.\n\n"
            "Return ONLY the resulting JSON object of extracted fields "
            "(the direct output of information_extraction_tool, with the "
            "two overrides above applied), with no extra commentary."
        ),
        expected_output=(
            "A single JSON object with the extracted applicant fields "
            "(applicant_name, address, aadhaar_number, pan_number, "
            "employer_name, monthly_income, bank_account, loan_amount, "
            "dob, phone)."
        ),
        agent=agents["extraction_specialist"],
        context=[analyse_documents],
    )

    # ── Task 3: Verification ───────────────────────────────────────────────
    verify_application = Task(
        description=(
            "Using the extracted applicant profile JSON from the previous "
            "task as 'extracted_info', and the following JSON list as "
            f"'documents':\n{doc_dicts_json}\n\n"
            "Call the loan_verification_rule_tool with these two arguments "
            "(both as JSON strings) to obtain the verification checks, "
            "verification_score, and status.\n\n"
            "Return ONLY the JSON object returned by the tool, with no "
            "extra commentary."
        ),
        expected_output=(
            "A single JSON object with 'checks' (list), "
            "'verification_score' (number 0-100), and 'status' "
            "(approved|manual_review|rejected)."
        ),
        agent=agents["verification_officer"],
        context=[extract_information],
    )

    # ── Task 4: Fraud Detection ─────────────────────────────────────────────
    detect_fraud = Task(
        description=(
            "Using the extracted applicant profile JSON from the "
            "'Data Extraction Specialist' task as 'extracted_info', the "
            f"following JSON list as 'documents':\n{doc_dicts_json}\n\n"
            f"and application_id={application_id}, call the "
            "fraud_detection_tool with these three arguments to obtain the "
            "risk_score, fraud_flag, and alerts.\n\n"
            "Return ONLY the JSON object returned by the tool, with no "
            "extra commentary."
        ),
        expected_output=(
            "A single JSON object with 'risk_score' (number 0-100), "
            "'fraud_flag' (boolean), and 'alerts' (list of strings)."
        ),
        agent=agents["fraud_investigator"],
        context=[extract_information],
    )

    # ── Task 5: Compile Final Report ────────────────────────────────────────
    compile_report = Task(
        description=(
            f"You have three pieces of context: (1) the extracted applicant "
            f"profile JSON from the Data Extraction Specialist, (2) the "
            f"verification result JSON from the Loan Verification Officer, "
            f"and (3) the fraud analysis JSON from the Fraud Investigator.\n\n"
            "Step 1: Determine the final_status:\n"
            "  - If the fraud analysis JSON has fraud_flag == true, "
            "final_status MUST be 'rejected'.\n"
            "  - Otherwise, final_status equals the 'status' field from the "
            "verification result JSON.\n\n"
            "Step 2: Call the pdf_report_generation_tool with:\n"
            f"  - application_id = {application_id}\n"
            f"  - applicant_name = the applicant_name from the extracted "
            f"profile (fallback to '{applicant_name}' if empty)\n"
            f"  - loan_amount = {loan_amount}\n"
            "  - extracted_info = the extracted profile JSON (as a JSON string)\n"
            "  - verification_result = the verification result JSON (as a "
            "JSON string)\n"
            "  - fraud_result = the fraud analysis JSON (as a JSON string)\n\n"
            "Step 3: Return ONLY a single JSON object with this exact shape "
            "(no extra commentary, no markdown fences):\n"
            "{\n"
            '  "final_status": "<approved|manual_review|rejected>",\n'
            '  "verification_score": <number from verification result>,\n'
            '  "risk_score": <number from fraud analysis>,\n'
            '  "fraud_flag": <boolean from fraud analysis>,\n'
            '  "extracted_info": <the extracted profile JSON object>,\n'
            '  "verification_details": <the verification result JSON object>,\n'
            '  "fraud_analysis": <the fraud analysis JSON object>,\n'
            '  "pdf_path": "<pdf_path from pdf_report_generation_tool, or null>",\n'
            '  "summary": "<2-4 sentence plain-English summary of the decision '
            'for the loan officer, referencing the key scores and any alerts>"\n'
            "}"
        ),
        expected_output=(
            "A single JSON object with final_status, verification_score, "
            "risk_score, fraud_flag, extracted_info, verification_details, "
            "fraud_analysis, pdf_path, and summary as specified."
        ),
        agent=agents["compliance_reporter"],
        context=[extract_information, verify_application, detect_fraud],
    )

    return [
        analyse_documents,
        extract_information,
        verify_application,
        detect_fraud,
        compile_report,
    ]
