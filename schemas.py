from pydantic import BaseModel, Field
from typing import Literal

class ExtractedTransaction(BaseModel):
    """Parses raw unstructured text strings into strict backend data primitives."""
    amount: float = Field(description="The exact monetary amount extracted from the text in Rupees.")
    item: str = Field(description="The specific item, merchant, bill type, or service mentioned (e.g., Swiggy, Electricity).")
    category: Literal["INCOME", "LOAN_DEBT", "STATIC_EXPENSE", "DYNAMIC_NECESSARY", "DYNAMIC_OPTIONAL", "IRRELEVANT"] = Field(
        description="Rigid classification based on ArthaIQ engine rules."
    )

class ArthaIQAPIResponse(BaseModel):
    """The structured data contract returned to our frontend application interface."""
    status: str = "success"
    amount: float
    item: str
    category: str
    aggressive_response: str = Field(description="The final punchy, scannable debt-killing advice containing financial anchors.")
