"""Automatic Speech Recognition module with multiple backend support."""

from .interfaces import IASRBackend, ASRResult, ModelInfo

__all__ = [
    'IASRBackend',
    'ASRResult', 
    'ModelInfo'
]