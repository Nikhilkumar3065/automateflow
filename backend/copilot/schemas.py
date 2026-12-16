from typing import Literal

from pydantic import BaseModel, ConfigDict


class ClassificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal[
        "sales",
        "support",
        "spam",
    ]
