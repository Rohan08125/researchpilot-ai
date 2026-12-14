"""Render a report from the verified state without generating new claims."""
from src.reporting.report_generator import render
from src.state import State


def write(state: State, mode: str) -> dict:
    return {"report": render(state, mode)}
