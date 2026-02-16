import json
import logging
import os
from typing import Any

from fastapi import UploadFile
from pypdf import PdfReader

from app.config import settings
from app.reasoning import groq_client, openrouter_client

logger = logging.getLogger(__name__)


async def process_syllabus(file: UploadFile, course_id: str) -> dict[str, Any]:
    """Ingest a syllabus PDF:
    1. Save file to disk.
    2. Extract text using pypdf.
    3. Use DeepSeek-R1 (or Llama 3) to extract structured data.
    """
    # 1. Save File
    if not os.path.exists(settings.UPLOAD_DIR):
        os.makedirs(settings.UPLOAD_DIR)

    file_path = os.path.join(settings.UPLOAD_DIR, f"{course_id}_{file.filename}")
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    # 2. Parse Text
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"

        # Limit text for context window if needed
        text = text[:10000]

    except Exception as e:
        logger.error(f"PDF parsing failed: {e}")
        return {"error": "Failed to parse PDF"}

    # 3. AI Extraction
    # We prefer DeepSeek-R1 for complex reasoning/extraction, but fallback to Groq Llama 3
    client = openrouter_client if openrouter_client else groq_client
    model = "deepseek/deepseek-r1" if openrouter_client else "llama-3.1-70b-versatile"

    if not client:
        logger.warning("No AI client available for extraction. returning raw text.")
        return {"raw_text_preview": text[:500], "status": "AI Extraction Skipped (No Keys)"}

    prompt = f"""
    Extract structured data from this syllabus for course {course_id}.
    Return ONLY valid JSON with these keys:
    - "grading_breakdown": dict of component -> percentage (e.g. {{"Midterm": 30, "Final": 40}})
    - "reading_list": list of strings (books/papers)
    - "topics": list of strings (weekly topics)
    
    Syllabus Text:
    {text}
    """

    try:
        completion = await client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a data extraction assistant. Output JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
        )
        response_content = completion.choices[0].message.content
        if not response_content:
            raise ValueError("Empty response from AI")
        data = json.loads(response_content)
        return data

    except Exception as e:
        logger.error(f"AI Extraction failed: {e}")
        return {"raw_text_preview": text[:200], "error": str(e)}
