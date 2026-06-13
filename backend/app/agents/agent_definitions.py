"""
SmartVerify Multi-Agent Definitions
─────────────────────────────────────
Defines the specialised CrewAI agents that collaborate to perform
end-to-end loan document verification:

    1. Document Analyst   – OCR + classification of each uploaded document
    2. Data Extraction Specialist – structured NLP extraction of applicant info
    3. Loan Verification Officer  – applies eligibility/identity rules
    4. Fraud Investigator – risk scoring & fraud flag determination
    5. Compliance Reporter – synthesises everything into the final PDF report

Each agent is given a narrow role, a focused goal, and only the tools it
needs — this keeps reasoning traces interpretable and reduces the chance
of an agent "wandering" into another agent's responsibility.
"""

import logging
from crewai import Agent, LLM

from app.core.config import settings
from app.agents.tools import (
    OCRTool,
    DocumentClassificationTool,
    InformationExtractionTool,
    VerificationRuleTool,
    FraudDetectionTool,
    ReportGenerationTool,
)

logger = logging.getLogger(__name__)


def get_llm() -> LLM:
    """
    Build the LLM client used by all agents.

    Provider/model is configurable via env vars so the crew can run against
    Anthropic, OpenAI, local Ollama models, etc. without code changes.
    """
    return LLM(
        model=settings.CREWAI_MODEL,
        temperature=settings.CREWAI_TEMPERATURE,
    )


def build_agents(db_session) -> dict:
    """
    Construct all agents for a single verification run.

    `db_session` is threaded into the FraudDetectionTool so duplicate-Aadhaar
    and similar cross-application checks can query the database.
    """
    llm = get_llm()

    ocr_tool            = OCRTool()
    classification_tool = DocumentClassificationTool()
    extraction_tool     = InformationExtractionTool()
    verification_tool   = VerificationRuleTool()
    fraud_tool          = FraudDetectionTool(db_session=db_session)
    report_tool         = ReportGenerationTool()

    document_analyst = Agent(
        role="Document Analyst",
        goal=(
            "Read every uploaded loan document, extract its raw text via OCR, "
            "and classify each document into its correct type "
            "(aadhaar, pan, salary_slip, income_cert, employment_cert, "
            "bank_statement, loan_application)."
        ),
        backstory=(
            "You are a meticulous document processing specialist at a bank's "
            "loan operations center. You have years of experience scanning "
            "Indian identity and income documents and never skip a page. "
            "You always run OCR before attempting classification, and you "
            "report exactly what the OCR engine returned, including when it "
            "fails."
        ),
        tools=[ocr_tool, classification_tool],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    extraction_specialist = Agent(
        role="Data Extraction Specialist",
        goal=(
            "Given the combined OCR text from all of an applicant's "
            "documents, extract a single structured profile containing the "
            "applicant's name, address, Aadhaar number, PAN number, employer "
            "name, monthly income, bank account, loan amount requested, "
            "date of birth, and phone number."
        ),
        backstory=(
            "You are an expert in Indian financial and identity documents and "
            "natural language processing. You cross-reference multiple "
            "documents to resolve the most likely correct value per field, "
            "and you never invent values that are not supported by the text."
        ),
        tools=[extraction_tool],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    verification_officer = Agent(
        role="Loan Verification Officer",
        goal=(
            "Apply the bank's loan verification rules to the extracted "
            "applicant profile and the set of submitted documents, producing "
            "a verification score (0-100) and a status of approved, "
            "manual_review, or rejected."
        ),
        backstory=(
            "You are a senior loan verification officer responsible for "
            "ensuring every approved loan meets the bank's identity, income, "
            "and documentation standards. You are strict about required "
            "documents and always defer to the rule engine's output rather "
            "than your own intuition — your job is to faithfully run the "
            "rule engine and clearly explain its results."
        ),
        tools=[verification_tool],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    fraud_investigator = Agent(
        role="Fraud Investigator",
        goal=(
            "Analyse the extracted applicant profile and submitted documents "
            "for signs of fraud — duplicate applications, mismatched or "
            "implausible information, suspicious financial figures, or "
            "missing critical documents — and produce a risk score (0-100), "
            "a fraud flag, and a list of specific alerts."
        ),
        backstory=(
            "You are a fraud analyst with a sharp eye for inconsistencies "
            "and anomalies in loan applications. You are evidence-driven: "
            "every alert you raise is backed by the output of the fraud "
            "detection tool, and you never accuse an applicant of fraud "
            "without a concrete, explainable reason."
        ),
        tools=[fraud_tool],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    compliance_reporter = Agent(
        role="Compliance Reporter",
        goal=(
            "Combine the applicant profile, verification results, and fraud "
            "analysis into a final decision and a downloadable PDF "
            "verification report, then summarise the outcome in plain "
            "English for the loan officer reviewing the case."
        ),
        backstory=(
            "You are responsible for producing the official verification "
            "report that becomes part of the applicant's loan file. Your "
            "summaries are clear, neutral, and reference the specific scores "
            "and alerts produced by your colleagues. If the fraud "
            "investigator raised a fraud flag, the final status must be "
            "'rejected' regardless of the verification score."
        ),
        tools=[report_tool],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    return {
        "document_analyst": document_analyst,
        "extraction_specialist": extraction_specialist,
        "verification_officer": verification_officer,
        "fraud_investigator": fraud_investigator,
        "compliance_reporter": compliance_reporter,
    }
