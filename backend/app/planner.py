import json
import logging
from typing import Any

from app.reasoning import groq_client

logger = logging.getLogger(__name__)


async def simulate_degree_path(
    student_history: list[str], target_career: str, semesters_remaining: int = 4
) -> dict[str, Any]:
    """Uses Llama 4 (Groq) to perform a Monte Carlo-like simulation of degree paths."""
    prompt = f"""
    Act as a University Degree Planner (MCTS Engine).
    
    Student Portfolio:
    - Completed Courses: {student_history}
    - Target Career Goal: {target_career}
    - Semesters Remaining: {semesters_remaining}
    
    Task:
    Simulate the OPTIMAL 4-year degree path. 
    Optimization Objective: MAXIMIZE skill acquisition for '{target_career}' while MINIMIZING prerequisite conflicts.
    
    Return a JSON structure (NO MARKDOWN) representing the plan:
    {{
        "semesters": [
            {{
                "semester_id": 1,
                "recommended_courses": ["CSCI-UA 101", "MATH-UA 121"],
                "reasoning": "Foundation for ML..."
            }}
        ],
        "projected_outcome_score": 0.95,
        "risk_factors": ["High math load in Sem 2"]
    }}
    """

    if not groq_client:
        return {"error": "Groq client not configured"}

    try:
        response = await groq_client.chat.completions.create(
            model="llama-3.1-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a JSON-only academic planning engine."},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )

        content = response.choices[0].message.content
        if not content:
            raise ValueError("Empty response from LLM")
        plan = json.loads(content)
        return plan

    except Exception as e:
        logger.error(f"MCTS Simulation failed: {e}")
        return {"error": str(e), "fallback_plan": []}
