import os
from google import genai
from google.genai import errors, types
from pydantic import ValidationError
from dotenv import load_dotenv
from schemas import ArthaIQAPIResponse, ExtractedTransaction

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE API KEY is missing.")

client = genai.Client(api_key=GOOGLE_API_KEY)


def _generate_contextual_response(context_text: str, mode: str) -> str:
    if mode == "audit":
        system_instruction = (
            "You are ArthaIQ, a practical personal-finance auditor. "
            "The user gives full balance-sheet context. "
            "Return a short beginner-friendly report in plain text only. "
            "STRICT RULES: "
            "1) Do NOT use markdown symbols like #, *, **, ---, or backticks. "
            "2) Keep total response under 12 lines. "
            "3) Use exactly these section labels with colons: "
            "SNAPSHOT:, RISKS:, ACTIONS (30 DAYS):, QUESTIONS:. "
            "4) In QUESTIONS, ask maximum 2 questions."
        )
    else:
        system_instruction = (
            "You are ArthaIQ in an active balance-sheet coaching chat. "
            "Use the provided context and chat history only. "
            "Answer clearly and practically. "
            "If key data is missing, ask one focused follow-up question. "
            "Keep response under 6 lines and avoid markdown symbols."
        )

    result = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=context_text,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.15,
        ),
    )

    if not result.text:
        raise ValueError("Empty AI response payload.")
    return result.text


def process_artha_iq_cycle(user_text: str) -> ArthaIQAPIResponse:
    """Run a stateless ArthaIQ cycle with optional balance-sheet context mode."""
    raw_text = user_text.strip()

    if raw_text.startswith("[ARTHAIQ_AUDIT]") or raw_text.startswith("[ARTHAIQ_CHAT]"):
        mode = "audit" if raw_text.startswith("[ARTHAIQ_AUDIT]") else "chat"
        context_text = raw_text.split("\n", 1)[1] if "\n" in raw_text else raw_text

        try:
            response_text = _generate_contextual_response(context_text=context_text, mode=mode)
        except (errors.APIError, ValueError) as err:
            print(f"Contextual AI Failure: {err}")
            return ArthaIQAPIResponse(
                amount=0.0,
                item="Balance Sheet",
                category="BALANCE_SHEET_ERROR",
                aggressive_response="AI service is busy. Please retry in a moment.",
            )

        return ArthaIQAPIResponse(
            amount=0.0,
            item="Balance Sheet",
            category="BALANCE_SHEET_REPORT" if mode == "audit" else "BALANCE_SHEET_CHAT",
            aggressive_response=response_text,
        )

    extraction_prompt = (
        "You are the data parsing layer of ArthaIQ. Extract transaction details accurately. "
        "CRITICAL: You MUST categorize the transaction into exactly one of these categories: "
        "'INCOME', 'LOAN_DEBT', 'STATIC_EXPENSE', 'DYNAMIC_NECESSARY', 'DYNAMIC_OPTIONAL', or 'IRRELEVANT'. "
        "If the user asks a non-financial random question, set amount to 0, item to 'None', "
        "and category strictly to 'IRRELEVANT'."
    )

    try:
        extracted_raw = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"Extract: {user_text}",
            config=types.GenerateContentConfig(
                system_instruction=extraction_prompt,
                response_mime_type="application/json",
                response_schema=ExtractedTransaction,
                temperature=0.0,
            ),
        )

        if extracted_raw.text is None:
            raise ValueError("Empty extraction payload returned.")

        json_string = extracted_raw.text.strip()
        if json_string.startswith("```"):
            json_string = json_string.strip("`")
            if json_string.lower().startswith("json"):
                json_string = json_string[4:].strip()

        if not json_string:
            raise ValueError("Empty extraction payload returned.")

        data = ExtractedTransaction.model_validate_json(json_string)
    except (errors.APIError, ValueError, ValidationError) as err:
        print(f"Extraction AI Failure: {err}")
        return ArthaIQAPIResponse(
            amount=0.0,
            item="Unknown",
            category="DYNAMIC_OPTIONAL",
            aggressive_response="System parsing error. Please try again.",
        )

    if data.category == "IRRELEVANT":
        return ArthaIQAPIResponse(
            amount=0.0,
            item="Off-Topic",
            category="IRRELEVANT",
            aggressive_response=(
                "I am ArthaIQ. Keep this about money only. "
                "Share your income, expense, debt, or balance-sheet details."
            ),
        )

    system_personality = (
        "You are ArthaIQ, a practical financial coach. "
        "No memory and no assumptions beyond current message. "
        "Respond in 3-5 short lines with actionable next steps."
    )

    advice_input = (
        f"User input: {user_text}\n"
        f"Detected category: {data.category}\n"
        f"Detected item: {data.item}\n"
        f"Detected amount: {data.amount}\n"
        "Return direct financial guidance."
    )

    try:
        final_generation = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=advice_input,
            config=types.GenerateContentConfig(
                system_instruction=system_personality,
                temperature=0.1,
            ),
        )
        advice_string = final_generation.text
        if not advice_string:
            raise ValueError("Empty advice payload.")
    except (errors.APIError, ValueError) as err:
        print(f"Advice AI Failure: {err}")
        return ArthaIQAPIResponse(
            amount=data.amount,
            item=data.item,
            category=data.category,
            aggressive_response="AI service is busy. Please retry in a moment.",
        )

    return ArthaIQAPIResponse(
        amount=data.amount,
        item=data.item,
        category=data.category,
        aggressive_response=advice_string,
    )
