import json
import logging
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import dataclass

from backend.app.config import OPENAI_API_KEY, OPENAI_MODEL
from backend.app.schemas.explanation import SopSource
from backend.app.services.sop_rag import SopChunk, retrieve_sop_passages

logger = logging.getLogger(__name__)

OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"
OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"


class SopUnavailableError(RuntimeError):
    """Raised when the external LLM service cannot generate an explanation."""


@dataclass(frozen=True)
class GeneratedExplanation:
    model: str
    explanation: str
    sources: list[SopSource]
    grounded: bool


def _build_inspection_summary(
    verdict: str,
    detections: list,
    language: str,
) -> tuple[str, str]:
    counts = Counter(item.label for item in detections)
    total = len(detections)

    if total == 0:
        query = (
            "PASS clean panel release verification"
            if language == "en"
            else "اجتاز الفحص صفيحة سليمة التحقق والإفراج"
        )
        summary = (
            "Verdict: PASS. Detected defects: 0."
            if language == "en"
            else "النتيجة: اجتاز الفحص. عدد العيوب المكتشفة: 0."
        )
        return query, summary

    parts = []
    for label, count in sorted(counts.items()):
        scores = [
            round(item.score * 100, 1)
            for item in detections
            if item.label == label
        ]
        parts.append(f"{label} x{count} (confidence {min(scores)}%-{max(scores)}%)")

    multi_hint = " multiple combined defects" if total > 1 or len(counts) > 1 else ""
    query = f"{verdict} {' '.join(counts.keys())}{multi_hint}"
    summary = (
        f"Verdict: {verdict}. Total defects: {total}. "
        f"Breakdown: {', '.join(parts)}."
    )
    return query, summary


def _make_excerpt(text: str, limit: int = 220) -> str:
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    joined = " ".join(lines)
    if len(joined) <= limit:
        return joined
    return joined[: limit - 3].rstrip() + "..."


def _build_prompts(
    summary: str,
    passages: list[tuple[SopChunk, float]],
    language: str,
) -> tuple[str, str]:
    if language == "ar":
        system_prompt = (
            "أنت مساعد جودة صناعية لفحص الصفائح المعدنية المطلية. "
            "اعتمد حصريًا على نصوص إجراءات التشغيل القياسية (SOP) المقدمة أدناه. "
            "اذكر رقم الإجراء (مثل SOP-01) لكل نقطة، ولا تخترع أي خطوات أو أرقام غير مذكورة. "
            "إذا لم توجد معلومات كافية في النصوص، صرّح بذلك بوضوح. اجعل الإجابة موجزة ومنظمة بنقاط."
        )
    else:
        system_prompt = (
            "You are an industrial quality assistant for painted sheet metal inspection. "
            "Base your answer strictly on the provided SOP passages below. "
            "Cite the SOP ID (e.g., SOP-01) for every point, never invent guidance or numbers, "
            "and state plainly if the passages do not cover a detail. Keep the response concise and bulleted."
        )

    sop_block = "\n\n".join(
        f"[{chunk.sop_id} | {chunk.headline}] ({chunk.title})\n{chunk.original_text}"
        for chunk, _ in passages
    )
    user_prompt = (
        f"Inspection findings (text only):\n{summary}\n\n"
        f"Retrieved SOP passages:\n{sop_block}"
    )
    return system_prompt, user_prompt


def _post_json(url: str, payload: dict, api_key: str, timeout: float = 25.0) -> dict:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _extract_responses_text(body: dict) -> str:
    if isinstance(body.get("output_text"), str) and body["output_text"].strip():
        return body["output_text"].strip()

    chunks: list[str] = []
    for item in body.get("output", []):
        for content in item.get("content", []):
            text = content.get("text")
            if isinstance(text, str) and text.strip():
                chunks.append(text.strip())
    return "\n".join(chunks).strip()


def _extract_chat_text(body: dict) -> str:
    choices = body.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    content = message.get("content")
    return content.strip() if isinstance(content, str) else ""


def _call_openai_model(
    model: str,
    api_key: str,
    system_prompt: str,
    user_prompt: str,
) -> str:
    responses_payload = {
        "model": model,
        "instructions": system_prompt,
        "input": user_prompt,
        "max_output_tokens": 650,
        "reasoning": {"effort": "low"},
    }

    try:
        body = _post_json(OPENAI_RESPONSES_URL, responses_payload, api_key)
        text = _extract_responses_text(body)
        if text:
            return text
    except urllib.error.HTTPError as error:
        if error.code not in (400, 404):
            detail = error.read().decode("utf-8", errors="ignore")
            logger.warning("OpenAI Responses API error %s: %s", error.code, detail)
            raise SopUnavailableError("Explanation service returned an error.") from error
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        logger.warning("OpenAI Responses API connection failed: %s", error)
        raise SopUnavailableError("Unable to reach explanation service.") from error

    chat_payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_completion_tokens": 650,
    }

    try:
        body = _post_json(OPENAI_CHAT_URL, chat_payload, api_key)
        text = _extract_chat_text(body)
        if not text:
            raise SopUnavailableError("Explanation service returned an empty response.")
        return text
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        TimeoutError,
        json.JSONDecodeError,
    ) as error:
        logger.warning("OpenAI Chat Completions fallback failed: %s", error)
        raise SopUnavailableError("Explanation service is currently unavailable.") from error


def generate_sop_explanation(
    verdict: str,
    detections: list,
    language: str = "en",
    api_key: str | None = None,
    model: str | None = None,
) -> GeneratedExplanation:
    """Retrieve matching SOP passages and generate a grounded explanation."""

    active_key = OPENAI_API_KEY if api_key is None else api_key
    active_model = model or OPENAI_MODEL

    if not active_key:
        raise SopUnavailableError("OpenAI API key is not configured.")

    query, summary = _build_inspection_summary(
        verdict=verdict,
        detections=detections,
        language=language,
    )

    retrieved = retrieve_sop_passages(
        query_text=query,
        language=language,
        top_k=3,
        min_score=0.25,
        api_key=active_key,
    )

    if not retrieved:
        fallback_text = (
            "لم يتم العثور على إرشادات ذات صلة في إجراءات التشغيل القياسية."
            if language == "ar"
            else "No relevant SOP guidance was found."
        )
        return GeneratedExplanation(
            model=active_model,
            explanation=fallback_text,
            sources=[],
            grounded=False,
        )

    system_prompt, user_prompt = _build_prompts(
        summary=summary,
        passages=retrieved,
        language=language,
    )
    explanation_text = _call_openai_model(
        model=active_model,
        api_key=active_key,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )

    sources = [
        SopSource(
            sop_id=chunk.sop_id,
            title=chunk.headline,
            excerpt=_make_excerpt(chunk.original_text),
            score=round(score, 3),
        )
        for chunk, score in retrieved
    ]

    return GeneratedExplanation(
        model=active_model,
        explanation=explanation_text,
        sources=sources,
        grounded=True,
    )
