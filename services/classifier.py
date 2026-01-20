# services/classifier.py
import os
import re
import json
import logging
import requests
from urllib.parse import unquote
import html
from config import settings

logger = logging.getLogger(__name__)

# text normalization
def normalize(text: str) -> str:
    """Decode URL encoding and HTML entities, then lowercase"""
    if not text:
        return ""
    text = unquote(str(text))
    text = html.unescape(text)
    return text.lower().strip()

# ========================
# 2. FAST KEYWORD + FUZZY CLASSIFIER
# ========================
class FastClassifier:
    def __init__(self):
        self.critical_phrases = [
            "move forward", "schedule a call", "schedule interview", "next round",
            "shortlisted", "availability", "regarding your application",
            "received your application", "application status", "hr team",
            "talent acquisition", "we'd like to proceed"
        ]
        self.high_value = ["hiring", "recruiter", "hr", "job offer", "opening"]
        self.context = ["python", "java", "developer", "engineer", "job", "role"]
        self.spam = ["unsubscribe", "newsletter", "sale", "discount", "loan"]

    def classify(self, subject: str, body: str, sender: str) -> tuple[str, float]:
        subject = normalize(subject)
        body = normalize(body)
        sender = normalize(sender)
        text = f"{subject} {body} {sender}"

        score = 0
        matches = []

        # Critical HR phrases = instant win
        for phrase in self.critical_phrases:
            if phrase in text:
                matches.append(phrase)
                score += 40

        # High-value keywords
        for kw in self.high_value:
            if kw in text:
                score += 15
                matches.append(kw)

        # Context keywords
        for kw in self.context:
            if kw in text:
                score += 5

        # Spam penalty
        spam_count = sum(1 for kw in self.spam if kw in text)
        score -= spam_count * 30

        # Sender domain bonus
        if any(domain in sender for domain in ["careers@", "hr@", "recruit@", "talent@", "hiring@"]):
            score += 20

        confidence = min(max(score / 50, 0), 1.0)

        logger.info(f"Fast classifier → score: {score}, confidence: {confidence:.2f}")

        if confidence >= 0.85:
            return "HR", confidence
        elif confidence >= 0.6:
            return "JOB", confidence
        elif confidence <= 0.25:
            return "OTHER", 1.0 - confidence
        else:
            return "UNCERTAIN", confidence

fast_classifier = FastClassifier()

# ========================
# 3. ROBUST LLM CALL (Pollination AI)
# ========================

def classify_with_llm(subject: str, body: str, sender: str) -> str:
    try:
        prompt = f"""
                    Classify this email strictly as one category.

                    HR = human recruiter wants to talk or proceed
                    JOB = automated job alert or application email
                    OTHER = spam, newsletter, etc.

                    Respond ONLY with valid JSON:
                    {{"category": "HR" or "JOB" or "OTHER"}}

                    Subject: {normalize(subject)}
                    From: {normalize(sender)}
                    Body preview: {normalize(body)[:1200]}

                    JSON:
                """.strip()

        response = requests.post(
            "https://text.pollinations.ai/",
            data=prompt,
            params={
                "model": "openai-fast" 
            },
            headers={
                "Content-Type": "text/plain"
            },
            timeout=10
        )

        if response.status_code != 200:
            logger.error(f"LLM HTTP {response.status_code}: {response.text}")
            return "JOB"  # safe fallback

        content = response.text.strip()

        # Remove markdown if present
        if "```" in content:
            content = content.replace("```json", "").replace("```", "").strip()

        # Extract JSON
        try:
            match = re.search(r"\{.*\}", content, re.DOTALL)
            if match:
                data = json.loads(match.group())
                category = data.get("category", "OTHER").upper()
            else:
                text = content.upper()
                if "HR" in text:
                    category = "HR"
                elif "JOB" in text:
                    category = "JOB"
                else:
                    category = "OTHER"
        except Exception as e:
            logger.error(f"JSON parse failed: {e}, raw={content}")
            category = "JOB"

        logger.info(f"LLM result: {category}")
        return category

    except Exception as e:
        logger.error(f"LLM failed completely: {e}")
        return "JOB"


# ========================
# 4. FINAL HYBRID DECISION
# ========================
def is_job_related(subject: str, body: str, sender: str) -> bool:
    """Tiered classifier: fast → confident → LLM fallback"""
    label, confidence = fast_classifier.classify(subject, body, sender)

    if confidence >= 0.85:
        logger.info(f"HIGH CONFIDENCE {label} → sending")
        return True
    if confidence <= 0.25:
        logger.info(f"HIGH CONFIDENCE spam → skipping")
        return False

    logger.info(f"MEDIUM confidence ({confidence:.2f}) → asking LLM")
    llm_result = classify_with_llm(subject, body, sender)
    return llm_result in ["HR", "JOB"]