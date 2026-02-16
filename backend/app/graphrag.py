import logging

import groq
import numpy as np
from sklearn.cluster import SpectralClustering

from app.config import settings
from app.database import DBCourse, SessionLocal

logger = logging.getLogger(__name__)


async def build_communities(n_clusters: int = 10):
    """GraphRAG Step 1: Cluster courses into semantic communities.
    Uses Spectral Clustering on embeddings.
    """
    db = SessionLocal()
    try:
        # Fetch all courses with embeddings
        courses = db.query(DBCourse).filter(DBCourse.embedding.is_not(None)).all()
        if not courses:
            logger.warning("No courses to cluster.")
            return

        ids = [c.id for c in courses]
        embeddings = np.array([c.embedding for c in courses])

        logger.info(f"Clustering {len(courses)} courses into {n_clusters} communities...")

        # Spectral Clustering (good for graph-like structures)
        clustering = SpectralClustering(
            n_clusters=n_clusters, assign_labels="discretize", random_state=42
        ).fit(embeddings)

        labels = clustering.labels_

        # Group by label
        clusters: dict[int, list[DBCourse]] = {}
        for idx, label in enumerate(labels):
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(courses[idx])

        # Create Community Nodes in Neo4j
        # This requires Neontology or direct driver.
        # For simplicity in this script, we'll just log/print,
        # assuming graph_models.py handles the Object-Graph mapping if we were fully connected.
        # In a real deployed startup, we'd persist these 'Community' nodes.

        logger.info("Generating Community Summaries...")

        community_summaries = {}

        for label, cluster_courses in clusters.items():
            # Summarize this cluster
            titles = [c.title for c in cluster_courses[:20]]  # Sample top 20
            prompt = f"""
            Analyze this cluster of university courses:
            {", ".join(titles)}
            
            1. Give this cluster a short 3-5 word Title (e.g. "Linear Algebra & Probability").
            2. Write a 2-sentence summary of the shared themes.
            
            Format: Title | Summary
            """

            # Use Groq for fast summary
            try:
                client = groq.AsyncGroq(api_key=settings.GROQ_API_KEY)
                completion = await client.chat.completions.create(
                    model="llama3-70b-8192",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=100,
                )
                response = completion.choices[0].message.content
                community_summaries[label] = response
                logger.info(f"Cluster {label}: {response}")

            except Exception as e:
                logger.error(f"Failed to summarize cluster {label}: {e}")

        return community_summaries

    finally:
        db.close()


async def global_search(query: str):
    """GraphRAG Step 2: Global Search via Map-Reduce.
    1. Map query to relevant communities.
    2. Reduce summaries to answer high-level question.
    """
    # specific implementation depends on how we persist communities.
    # For now, we'll assume we have a way to search over community summaries.
    pass
