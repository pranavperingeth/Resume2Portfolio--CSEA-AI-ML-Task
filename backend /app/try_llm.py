"""Smoke test: python -m app.try_llm"""
from app.llm import call_llm

print(call_llm("You are terse.", "Say hello in five words."))
