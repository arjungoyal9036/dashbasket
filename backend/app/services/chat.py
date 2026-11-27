import logging
import os
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, status
import httpx
from openai import APIError, OpenAI

from ..database import connection
from ..schemas import ChatRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

SYSTEM_INSTRUCTIONS = """You are DashBasket's friendly grocery shopping assistant.
Answer briefly and warmly. Use only the current catalog context for product,
price, and availability facts. You can suggest products and explain this demo's
delivery and checkout flow, but cannot edit a basket, place orders, authorize
payments, or promise an exact delivery time. Never ask for card numbers,
passwords, API keys, or other credentials. If asked about something outside
DashBasket shopping, explain that you can help with groceries and this demo."""

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class ChatProviderError(Exception):
    pass


def catalog_context() -> str:
    with connection("catalog") as database:
        products = database.execute(
            """SELECT name, category, price, unit, stock, description
               FROM products ORDER BY id"""
        ).fetchall()
    return "\n".join(
        f"- {product['name']} ({product['category']}): Rs {product['price']} per "
        f"{product['unit']}; {product['stock']} in demo stock. {product['description']}"
        for product in products
    )


def generate_with_gemini(api_key: str, instructions: str, request: ChatRequest) -> str:
    model = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash")
    contents = [
        {
            "role": "model" if message.role == "assistant" else "user",
            "parts": [{"text": message.content}],
        }
        for message in request.messages
    ]
    try:
        with httpx.Client(timeout=30) as client:
            response = client.post(
                GEMINI_API_URL.format(model=quote(model, safe="")),
                headers={"x-goog-api-key": api_key},
                json={
                    "system_instruction": {"parts": [{"text": instructions}]},
                    "contents": contents,
                    "generationConfig": {"maxOutputTokens": 512},
                },
            )
            response.raise_for_status()
            payload = response.json()
    except httpx.HTTPStatusError as error:
        logger.warning("Gemini chat request failed with HTTP %s", error.response.status_code)
        raise ChatProviderError("Gemini chat request failed.") from error
    except httpx.RequestError as error:
        logger.warning("Gemini chat request could not reach the provider: %s", type(error).__name__)
        raise ChatProviderError("Gemini chat request could not reach the provider.") from error

    candidates = payload.get("candidates", [])
    for candidate in candidates:
        parts = candidate.get("content", {}).get("parts", [])
        text = "".join(part.get("text", "") for part in parts if isinstance(part.get("text"), str))
        if text.strip():
            return text.strip()

    logger.warning("Gemini returned no text candidate")
    raise ChatProviderError("Gemini returned no text response.")


def generate_with_openai(api_key: str, instructions: str, request: ChatRequest) -> str:
    try:
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=os.getenv("OPENAI_CHAT_MODEL", "gpt-4.1-mini"),
            instructions=instructions,
            input=[message.model_dump() for message in request.messages],
        )
    except APIError as error:
        logger.warning("OpenAI chat request failed with %s", type(error).__name__)
        raise ChatProviderError("OpenAI chat request failed.") from error

    if not response.output_text:
        logger.warning("OpenAI returned an empty chat response")
        raise ChatProviderError("OpenAI returned no text response.")
    return response.output_text


@router.post("")
def reply_to_customer(request: ChatRequest):
    if request.messages[-1].role != "user":
        raise HTTPException(
            status_code=422,
            detail="The last chat message must be from the user.",
        )

    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not gemini_api_key and not openai_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chatbot is not configured. Add GEMINI_API_KEY or OPENAI_API_KEY to the project .env file and restart FastAPI.",
        )

    instructions = f"{SYSTEM_INSTRUCTIONS}\n\nCurrent demo catalog:\n{catalog_context()}"
    if gemini_api_key:
        try:
            return {"reply": generate_with_gemini(gemini_api_key, instructions, request)}
        except ChatProviderError:
            if not openai_api_key:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="The Gemini shopping assistant is unavailable right now. Please try again.",
                ) from None
            logger.info("Gemini unavailable; trying configured OpenAI chat fallback")

    if openai_api_key:
        try:
            return {"reply": generate_with_openai(openai_api_key, instructions, request)}
        except ChatProviderError:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="The shopping assistant could not respond right now. Please try again.",
            ) from None

    logger.error("Chat providers are not configured")
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="The shopping assistant is not configured.",
    )
