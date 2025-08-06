"""Machine Translation module with multiple backend support."""

from .interfaces import IMTBackend, TranslationResult, ModelInfo

__all__ = [
    'IMTBackend',
    'TranslationResult',
    'ModelInfo'
]