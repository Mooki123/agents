"""
Filler Word Filter Module

This module provides intelligent filtering of filler words and sounds during
real-time conversations. It prevents false interruptions caused by filler sounds
like "uh", "umm", "hmm" when the agent is speaking, while still allowing them
to be recognized as valid speech when the agent is quiet.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Sequence

logger = logging.getLogger(__name__)


@dataclass
class FillerWordFilterConfig:
    """Configuration for filler word filtering."""

    filler_words: Sequence[str]
    """List of filler words/sounds to filter (e.g., ['uh', 'umm', 'hmm', 'haan'])"""

    min_confidence_threshold: float = 0.0
    """Minimum ASR confidence to consider for filtering (0.0-1.0)"""

    enable_fuzzy_matching: bool = True
    """Enable fuzzy matching for filler detection (e.g., 'uhhh' matches 'uh')"""

    max_non_filler_words: int = 0
    """Maximum number of non-filler words allowed for input to be considered filler-only.
    0 means only pure filler words will be filtered."""

    case_sensitive: bool = False
    """Whether filler word matching should be case-sensitive"""

    def __post_init__(self):
        """Normalize filler words based on configuration."""
        if not self.case_sensitive:
            self.filler_words = [word.lower() for word in self.filler_words]


class FillerWordFilter:
    """
    Intelligent filter for detecting and handling filler words during conversation.
    
    This filter analyzes transcribed speech to determine if it consists primarily
    of filler words (like "uh", "umm", "hmm") that should not trigger agent
    interruptions when the agent is speaking.
    """

    def __init__(self, config: FillerWordFilterConfig):
        """
        Initialize the filler word filter.
        
        Args:
            config: Configuration object specifying filler words and filtering rules
        """
        self._config = config
        self._compiled_patterns = self._compile_patterns()
        logger.info(
            f"FillerWordFilter initialized with {len(config.filler_words)} filler words: "
            f"{', '.join(config.filler_words)}"
        )

    def _compile_patterns(self) -> list[re.Pattern]:
        """Compile regex patterns for filler word matching."""
        patterns = []
        for word in self._config.filler_words:
            if self._config.enable_fuzzy_matching:
                # Allow repeated characters for fuzzy matching (e.g., "uhhh" matches "uh")
                fuzzy_word = ""
                for char in word:
                    fuzzy_word += f"{re.escape(char)}+"
                pattern = rf"\b{fuzzy_word}\b"
            else:
                pattern = rf"\b{re.escape(word)}\b"
            
            flags = 0 if self._config.case_sensitive else re.IGNORECASE
            patterns.append(re.compile(pattern, flags))
        
        return patterns

    def is_filler_only(
        self,
        transcript: str,
        confidence: float = 1.0,
        log_decision: bool = True,
    ) -> bool:
        """
        Determine if a transcript consists only of filler words.
        
        Args:
            transcript: The transcribed text to analyze
            confidence: ASR confidence score (0.0-1.0)
            log_decision: Whether to log the filtering decision
        
        Returns:
            True if the transcript is filler-only and should be ignored during
            agent speech, False if it contains meaningful content that should
            trigger an interruption.
        """
        if not transcript or not transcript.strip():
            return True

        # Check confidence threshold
        if confidence < self._config.min_confidence_threshold:
            if log_decision:
                logger.debug(
                    f"Low confidence ({confidence:.2f}) transcript ignored: '{transcript}'"
                )
            return True

        # Normalize the transcript
        text = transcript.strip()
        if not self._config.case_sensitive:
            text = text.lower()

        # Remove all filler words from the transcript
        remaining_text = text
        filler_matches = []
        
        for pattern in self._compiled_patterns:
            matches = pattern.findall(remaining_text)
            filler_matches.extend(matches)
            remaining_text = pattern.sub("", remaining_text)

        # Clean up remaining text (remove extra whitespace and punctuation)
        remaining_text = re.sub(r'[^\w\s]', '', remaining_text)
        remaining_text = ' '.join(remaining_text.split())

        # Count non-filler words
        non_filler_words = remaining_text.split() if remaining_text else []
        num_non_filler = len(non_filler_words)

        is_filler = num_non_filler <= self._config.max_non_filler_words

        if log_decision:
            if is_filler:
                logger.info(
                    f"[FILLER DETECTED] Ignoring: '{transcript}' "
                    f"(matched: {', '.join(filler_matches) if filler_matches else 'none'}, "
                    f"non-filler words: {num_non_filler})"
                )
            else:
                logger.info(
                    f"[VALID SPEECH] Processing: '{transcript}' "
                    f"(non-filler words: {num_non_filler}, words: {non_filler_words})"
                )

        return is_filler

    def extract_fillers(self, transcript: str) -> list[str]:
        """
        Extract all filler words found in the transcript.
        
        Args:
            transcript: The transcribed text to analyze
        
        Returns:
            List of filler words found in the transcript
        """
        text = transcript.strip()
        if not self._config.case_sensitive:
            text = text.lower()

        fillers = []
        for pattern in self._compiled_patterns:
            matches = pattern.findall(text)
            fillers.extend(matches)

        return fillers

    def update_config(self, new_config: FillerWordFilterConfig) -> None:
        """
        Dynamically update the filter configuration.
        
        Args:
            new_config: New configuration to apply
        """
        self._config = new_config
        self._compiled_patterns = self._compile_patterns()
        logger.info(
            f"FillerWordFilter config updated with {len(new_config.filler_words)} filler words"
        )

    @property
    def config(self) -> FillerWordFilterConfig:
        """Get the current filter configuration."""
        return self._config


# Default filler word configurations for different languages

DEFAULT_ENGLISH_FILLERS = [
    "uh", "um", "umm", "hmm", "hm", "mm", "mhm", "uh-huh",
    "er", "ah", "eh", "uhh", "mmm"
]

DEFAULT_HINDI_FILLERS = [
    "haan", "achha", "theek", "toh", "matlab"
]

DEFAULT_MIXED_FILLERS = DEFAULT_ENGLISH_FILLERS + DEFAULT_HINDI_FILLERS


def create_default_filter(
    language: str = "english",
    additional_fillers: Sequence[str] | None = None,
    **config_kwargs,
) -> FillerWordFilter:
    """
    Create a filler word filter with default configuration.
    
    Args:
        language: Language preset ("english", "hindi", or "mixed")
        additional_fillers: Additional filler words to include
        **config_kwargs: Additional configuration parameters
    
    Returns:
        Configured FillerWordFilter instance
    """
    if language == "english":
        fillers = list(DEFAULT_ENGLISH_FILLERS)
    elif language == "hindi":
        fillers = list(DEFAULT_HINDI_FILLERS)
    elif language == "mixed":
        fillers = list(DEFAULT_MIXED_FILLERS)
    else:
        raise ValueError(f"Unknown language preset: {language}")

    if additional_fillers:
        fillers.extend(additional_fillers)

    config = FillerWordFilterConfig(filler_words=fillers, **config_kwargs)
    return FillerWordFilter(config)

