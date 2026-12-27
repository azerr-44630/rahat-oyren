"""Training package re-export of the optional backend local model."""
from app.services.rahat_ai.local_model import CausalBlock, TinyCausalLM, TinyCausalLMConfig

__all__ = ["CausalBlock", "TinyCausalLM", "TinyCausalLMConfig"]
