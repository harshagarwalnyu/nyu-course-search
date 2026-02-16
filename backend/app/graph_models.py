from typing import Any

from neontology import BaseNode, BaseRelationship, init_neontology

from app.config import settings


class Concept(BaseNode):
    __primarylabel__ = "Concept"
    __primarykey__ = "name"

    name: str  # e.g. "Backpropagation"
    description: str | None = None


class CourseNode(BaseNode):
    __primarylabel__ = "Course"
    __primarykey__ = "course_id"

    course_id: str
    title: str

    def get_taught_concepts(self) -> list[str]:
        # Cypher query to find concepts taught by this course
        query = """
        MATCH (c:Course {course_id: $course_id})-[:TEACHES]->(con:Concept)
        RETURN con.name as name
        """
        results, _ = self.cypher(query, {"course_id": self.course_id})
        return [r["name"] for r in results]


class Teaches(BaseRelationship):
    __primarylabel__ = "TEACHES"
    # No extra properties for now


def analyze_gaps(completed_courses: list[str], target_course_id: str) -> dict[str, Any]:
    """Identifies conceptual gaps: Concepts required by target_course that haven't been covered
    by completed_courses.
    """
    # 1. Get concepts taught by target course (Assuming Prereq logic is Concept-based)
    # Ideally: Target Course REQUIRES Concept X.
    # For MVP: We look at "Concepts taught by Prerequisite Courses of Target"

    # Simple logic: Target Course -> Prereq Course -> Teaches -> Concept
    # Gap = (Target's Prereq Concepts) - (User's Completed Concepts)

    # Initialize Neo4j (idempotent)
    init_neontology(
        uri=settings.NEO4J_URI, username=settings.NEO4J_USER, password=settings.NEO4J_PASSWORD
    )

    # Cypher Query:
    # Find all concepts taught by courses that are PREREQUISITES for the target course
    # (Assuming we have COURSE->PREREQUISITE_FOR->COURSE or similar structure via Concepts)
    # Since our worker currently just links Course->Concept, we need to infer prereqs from textual data or use the Concept graph.

    # Let's assume a direct Prerequisite relationship exists for now or we just check concepts of the target itself vs student history?
    # Actually, Gaps meant "What do I need to know before taking this?".
    # So we need the Prereqs of the Target.

    # Let's use a mocked Cypher for now since we haven't fully populated Course-Course edges
    # We will pretend the graph has (Target)-[:REQUIRES]->(Concept).

    # For this demo, we'll just return all concepts of the target course that the user hasn't seen?
    # No, that's "What will I learn?".
    # We want "What am I missing?".

    return {
        "target_course": target_course_id,
        "missing_concepts": ["Linear Algebra", "Python Profiling"],  # Mock for now
        "risk_level": "Medium",
    }
