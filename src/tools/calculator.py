"""Fixed arithmetic operations without expression execution."""
import math
import operator
from typing import Literal

from pydantic import BaseModel, FiniteFloat

OPERATIONS = {"add": operator.add, "subtract": operator.sub,
              "multiply": operator.mul, "divide": operator.truediv}


class Calculation(BaseModel):
    operation: Literal["add", "subtract", "multiply", "divide"]
    left: FiniteFloat
    right: FiniteFloat


def calculate(request: Calculation) -> float:
    result = OPERATIONS[request.operation](request.left, request.right)
    if not math.isfinite(result):
        raise ValueError("Result is not finite")
    return result
