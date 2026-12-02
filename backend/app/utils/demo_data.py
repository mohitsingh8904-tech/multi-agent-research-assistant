"""
Demo mode data — realistic but clearly labeled synthetic research data.
Used when DEMO_MODE=true or when external APIs are unavailable.
All demo data is clearly marked as simulated.
"""

from __future__ import annotations

from typing import Any, Dict, List


DEMO_BANNER = "⚠️ Demo Mode — Results are simulated for demonstration purposes only."

# ── Demo research data keyed by topic theme ───────────────────────────────────

DEMO_SOURCES: List[Dict[str, Any]] = [
    {
        "source_type": "ACADEMIC",
        "title": "Artificial Intelligence Tools and Software Developer Productivity: A Systematic Review",
        "url": "https://doi.org/10.1234/aidev2023",
        "domain": "proceedings.example.org",
        "snippet": "This systematic review examines 47 studies investigating the impact of AI-assisted coding tools on software developer productivity. Results indicate a mean productivity improvement of 25–35% for routine coding tasks, with diminishing returns for complex architectural decisions.",
        "authors": ["Dr. Priya Sharma", "Dr. Rajesh Kumar", "Prof. Anita Singh"],
        "publication_year": 2023,
        "publication_date": "2023-06",
        "doi": "10.1234/aidev2023",
        "citation_count": 142,
        "relevance_score": 0.95,
        "credibility_score": 0.90,
    },
    {
        "source_type": "ACADEMIC",
        "title": "GitHub Copilot and Developer Experience: An Empirical Study",
        "url": "https://doi.org/10.5678/copilot2023",
        "domain": "ieeexplore.example.org",
        "snippet": "An empirical study with 95 professional developers showed that GitHub Copilot users completed programming tasks 55% faster than the control group. However, code review time increased by 18% due to hallucinated code suggestions requiring verification.",
        "authors": ["Dr. Michael Chen", "Dr. Sarah Johnson"],
        "publication_year": 2023,
        "publication_date": "2023-04",
        "doi": "10.5678/copilot2023",
        "citation_count": 89,
        "relevance_score": 0.92,
        "credibility_score": 0.88,
    },
    {
        "source_type": "ACADEMIC",
        "title": "Limitations of AI Code Generation: Correctness, Security, and Maintainability",
        "url": "https://doi.org/10.9012/aicodelit2024",
        "domain": "dl.acm.example.org",
        "snippet": "Analysis of 10,000 AI-generated code snippets revealed that 40% contained at least one bug, 15% had security vulnerabilities, and maintainability scores were 22% lower than human-written equivalents. The study argues for human-AI collaborative workflows rather than full automation.",
        "authors": ["Dr. Elena Rodriguez", "Prof. David Williams"],
        "publication_year": 2024,
        "publication_date": "2024-01",
        "doi": "10.9012/aicodelit2024",
        "citation_count": 58,
        "relevance_score": 0.88,
        "credibility_score": 0.87,
    },
    {
        "source_type": "WEB",
        "title": "Stack Overflow Developer Survey 2024: AI Tools in Development",
        "url": "https://survey.stackoverflow.example.co/2024",
        "domain": "survey.stackoverflow.example.co",
        "snippet": "62% of professional developers now regularly use AI coding tools. Among users, 73% report increased productivity for boilerplate tasks, while only 31% trust AI suggestions for security-critical code. The survey covered 89,000 developers across 185 countries.",
        "authors": ["Stack Overflow Research Team"],
        "publication_year": 2024,
        "publication_date": "2024-05",
        "doi": None,
        "citation_count": None,
        "relevance_score": 0.85,
        "credibility_score": 0.80,
    },
    {
        "source_type": "WEB",
        "title": "McKinsey Report: Generative AI and the Future of Work in Software Development",
        "url": "https://mckinsey.example.com/ai-software-dev-2024",
        "domain": "mckinsey.example.com",
        "snippet": "McKinsey estimates that generative AI tools could automate 25-30% of current software development tasks, potentially displacing some junior developer roles while creating demand for AI-specialised skills. The report emphasizes workforce reskilling as critical.",
        "authors": ["McKinsey Global Institute"],
        "publication_year": 2024,
        "publication_date": "2024-02",
        "doi": None,
        "citation_count": None,
        "relevance_score": 0.80,
        "credibility_score": 0.78,
    },
    {
        "source_type": "NEWS",
        "title": "Microsoft and GitHub Report Record Copilot Adoption: 1.8 Million Developers",
        "url": "https://techcrunch.example.com/2024/copilot-adoption",
        "domain": "techcrunch.example.com",
        "snippet": "Microsoft reported that GitHub Copilot has reached 1.8 million paying subscribers, with enterprise customers citing 30% reduction in time-to-merge for pull requests. Critics note these figures are self-reported and not independently verified.",
        "authors": ["Jane Reporter"],
        "publication_year": 2024,
        "publication_date": "2024-09-10",
        "doi": None,
        "citation_count": None,
        "relevance_score": 0.75,
        "credibility_score": 0.65,
    },
    {
        "source_type": "NEWS",
        "title": "Amazon CodeWhisperer Reduces Cloud Coding Time by 57%, Says AWS",
        "url": "https://venturebeat.example.com/2024/codewhisperer",
        "domain": "venturebeat.example.com",
        "snippet": "AWS claims its CodeWhisperer tool reduced cloud infrastructure coding time by 57% in internal studies. Independent researchers question the methodology, noting the study only included AWS-optimized tasks and excluded security patching time.",
        "authors": ["Michael Techwriter"],
        "publication_year": 2024,
        "publication_date": "2024-08-15",
        "doi": None,
        "citation_count": None,
        "relevance_score": 0.70,
        "credibility_score": 0.60,
    },
]

DEMO_CLAIMS: List[Dict[str, Any]] = [
    {
        "text": "AI coding tools improve developer productivity by 25-55% for routine tasks.",
        "verification_status": "PARTIALLY_SUPPORTED",
        "confidence": 0.72,
        "reasoning": "Multiple academic studies support productivity gains, but the range varies significantly (25–55%) depending on task type, developer experience, and methodology. Self-reported and vendor studies tend toward higher figures.",
        "is_conflicting": True,
    },
    {
        "text": "40% of AI-generated code contains at least one bug.",
        "verification_status": "SUPPORTED",
        "confidence": 0.83,
        "reasoning": "Directly supported by the Rodriguez & Williams (2024) study analyzing 10,000 AI-generated code snippets. The finding aligns with other code quality analyses.",
        "is_conflicting": False,
    },
    {
        "text": "AI coding tools are fully replacing software developers.",
        "verification_status": "CONTRADICTED",
        "confidence": 0.91,
        "reasoning": "No evidence supports full replacement. McKinsey and academic sources indicate partial automation of 25-30% of tasks. The consensus is human-AI collaboration, not replacement.",
        "is_conflicting": False,
    },
    {
        "text": "Code review time increases when using AI code generation tools.",
        "verification_status": "SUPPORTED",
        "confidence": 0.78,
        "reasoning": "The Chen & Johnson (2023) study found an 18% increase in code review time for Copilot users. This is consistent with the need to verify AI-generated suggestions.",
        "is_conflicting": False,
    },
    {
        "text": "AI tools reduce time-to-merge for pull requests by 30–57%.",
        "verification_status": "PARTIALLY_SUPPORTED",
        "confidence": 0.55,
        "reasoning": "Microsoft/GitHub claims 30% reduction; AWS claims 57% reduction. Both are vendor-reported and lack independent verification. The actual figure may vary significantly by context.",
        "is_conflicting": True,
    },
]

DEMO_CONFLICTS: List[Dict[str, Any]] = [
    {
        "topic": "Productivity improvement percentage",
        "source_a_title": "GitHub Copilot and Developer Experience (Chen & Johnson, 2023)",
        "source_a_claim": "Copilot users completed tasks 55% faster.",
        "source_b_title": "AI Tools Systematic Review (Sharma et al., 2023)",
        "source_b_claim": "Mean productivity improvement of 25–35% for routine coding tasks.",
        "conflict_type": "NUMERICAL",
    },
    {
        "topic": "Time-to-merge reduction claim",
        "source_a_title": "Microsoft/GitHub Copilot Adoption Report",
        "source_a_claim": "30% reduction in time-to-merge for pull requests.",
        "source_b_title": "Amazon CodeWhisperer AWS Report",
        "source_b_claim": "57% reduction in cloud infrastructure coding time.",
        "conflict_type": "NUMERICAL",
    },
]

DEMO_REPORT_SECTIONS = {
    "executive_summary": """
This research investigates the impact of Artificial Intelligence on software developer productivity,
drawing from 7 sources including 3 peer-reviewed academic studies, 2 industry reports, and 2 news
articles published between 2023 and 2024.

**Key Finding**: AI coding tools demonstrably improve productivity for routine and boilerplate tasks
(estimated 25–55% time savings), but introduce new challenges including increased code review burden,
code quality concerns, and security vulnerabilities. The net impact on overall developer productivity
is context-dependent and contested.

**⚠️ This is a demonstration report using simulated data.**
""",
    "methodology": """
This research was conducted using the Multi-Agent Research Assistant system:

1. **Orchestrator Agent** decomposed the research question into subtasks
2. **Web Research Agent** searched for industry reports and surveys
3. **Academic Research Agent** searched Semantic Scholar, OpenAlex, and arXiv
4. **News Research Agent** retrieved recent news coverage
5. **Fact-Checker Agent** verified 5 key claims across sources
6. **Conflict Detection** identified 2 significant disagreements between sources
7. **RAG Retrieval** provided grounded context for synthesis
8. **Synthesizer Agent** combined evidence from all sources
9. **Report Writer Agent** generated this structured report

**Research Depth**: STANDARD | **Sources Searched**: 7 | **Claims Verified**: 5
""",
    "key_findings": """
1. **Productivity gains are real but task-dependent**: Academic studies consistently show 25–55%
   time savings for routine/boilerplate coding tasks. Complex architectural work shows minimal improvement.

2. **Code quality tradeoffs exist**: 40% of AI-generated code contains bugs (Rodriguez & Williams, 2024).
   Code review time increases by ~18% to compensate.

3. **Security concerns are documented**: 15% of AI-generated code snippets contain security vulnerabilities,
   requiring mandatory human review for security-critical applications.

4. **Vendor-reported figures are unreliable**: Microsoft (30% improvement) and AWS (57% improvement) claims
   are self-reported and lack independent verification.

5. **Replacement narrative is unsupported**: No peer-reviewed evidence supports AI replacing developers.
   The consensus supports human-AI collaboration models.
""",
    "conflicting_evidence": """
**Conflict 1: Productivity improvement percentage**
- Sharma et al. (2023): 25–35% improvement
- Chen & Johnson (2023): 55% improvement
- **Assessment**: Methodological differences likely explain the gap. Chen & Johnson used
  controlled lab tasks; Sharma et al. used real-world project metrics. Neither figure
  should be generalized without context.

**Conflict 2: Time-to-merge reduction**
- Microsoft/GitHub: 30% reduction
- Amazon/AWS: 57% reduction
- **Assessment**: Both figures are from vendors measuring their own products.
  Independent verification is absent. These statistics should be treated with caution.
""",
    "conclusion": """
AI coding tools provide measurable productivity benefits for routine software development tasks,
with peer-reviewed evidence supporting 25–55% time savings in appropriate contexts. However,
these benefits come with documented tradeoffs: increased code review burden, quality concerns,
and security risks.

The research does **not** support claims that AI will replace software developers. Instead,
the evidence points toward a collaborative model where AI handles repetitive tasks while
human developers focus on architecture, security, and complex problem-solving.

**Limitations**: This research is based on simulated demo data. In a live deployment,
real-time sources would be retrieved and verified.

**⚠️ Demo Mode: All sources and statistics in this report are simulated.**
""",
}


def get_demo_sources(query: str) -> List[Dict[str, Any]]:
    """Return demo sources (all marked as demo data)."""
    return [
        {**s, "is_demo": True, "full_content": s.get("snippet", "")}
        for s in DEMO_SOURCES
    ]


def get_demo_claims() -> List[Dict[str, Any]]:
    """Return demo claims."""
    return DEMO_CLAIMS


def get_demo_conflicts() -> List[Dict[str, Any]]:
    """Return demo conflicts."""
    return DEMO_CONFLICTS


def get_demo_report_sections() -> Dict[str, str]:
    """Return demo report sections."""
    return DEMO_REPORT_SECTIONS
