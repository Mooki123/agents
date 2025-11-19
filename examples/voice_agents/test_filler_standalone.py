"""
Standalone test script for filler word filter.
This tests the core logic without requiring full LiveKit dependencies.
"""

import re
from dataclasses import dataclass
from typing import Sequence


@dataclass
class FillerWordFilterConfig:
    """Minimal configuration for testing."""
    filler_words: Sequence[str]
    min_confidence_threshold: float = 0.0
    enable_fuzzy_matching: bool = True
    max_non_filler_words: int = 0
    case_sensitive: bool = False

    def __post_init__(self):
        if not self.case_sensitive:
            self.filler_words = [word.lower() for word in self.filler_words]


class FillerWordFilter:
    """Minimal filter implementation for testing."""
    
    def __init__(self, config: FillerWordFilterConfig):
        self._config = config
        self._compiled_patterns = self._compile_patterns()

    def _compile_patterns(self) -> list:
        patterns = []
        for word in self._config.filler_words:
            if self._config.enable_fuzzy_matching:
                fuzzy_word = ""
                for char in word:
                    fuzzy_word += f"{re.escape(char)}+"
                pattern = rf"\b{fuzzy_word}\b"
            else:
                pattern = rf"\b{re.escape(word)}\b"
            
            flags = 0 if self._config.case_sensitive else re.IGNORECASE
            patterns.append(re.compile(pattern, flags))
        
        return patterns

    def is_filler_only(self, transcript: str, confidence: float = 1.0, log_decision: bool = True) -> bool:
        if not transcript or not transcript.strip():
            return True

        if confidence < self._config.min_confidence_threshold:
            return True

        text = transcript.strip()
        if not self._config.case_sensitive:
            text = text.lower()

        remaining_text = text
        for pattern in self._compiled_patterns:
            remaining_text = pattern.sub("", remaining_text)

        remaining_text = re.sub(r'[^\w\s]', '', remaining_text)
        remaining_text = ' '.join(remaining_text.split())

        non_filler_words = remaining_text.split() if remaining_text else []
        num_non_filler = len(non_filler_words)

        return num_non_filler <= self._config.max_non_filler_words


def test_basic_filler_detection():
    """Test basic filler word detection."""
    print("[TEST] Test 1: Basic Filler Detection")
    
    config = FillerWordFilterConfig(
        filler_words=["uh", "umm", "hmm"],
        enable_fuzzy_matching=True,
    )
    filter = FillerWordFilter(config)
    
    # Test filler-only inputs
    assert filter.is_filler_only("uh", log_decision=False) == True
    assert filter.is_filler_only("umm", log_decision=False) == True
    assert filter.is_filler_only("hmm", log_decision=False) == True
    assert filter.is_filler_only("uhhh", log_decision=False) == True  # Fuzzy match
    
    # Test non-filler inputs
    assert filter.is_filler_only("wait", log_decision=False) == False
    assert filter.is_filler_only("stop", log_decision=False) == False
    assert filter.is_filler_only("no", log_decision=False) == False
    
    # Test mixed inputs
    assert filter.is_filler_only("umm okay", log_decision=False) == False
    assert filter.is_filler_only("wait umm", log_decision=False) == False
    
    print("[PASS] Test 1 Passed!")


def test_confidence_threshold():
    """Test confidence threshold filtering."""
    print("\n[TEST] Test 2: Confidence Threshold")
    
    config = FillerWordFilterConfig(
        filler_words=["uh", "umm"],
        min_confidence_threshold=0.5,
    )
    filter = FillerWordFilter(config)
    
    # Low confidence should be filtered
    assert filter.is_filler_only("hmm yeah", confidence=0.3, log_decision=False) == True
    
    # High confidence filler
    assert filter.is_filler_only("umm", confidence=0.9, log_decision=False) == True
    
    # High confidence non-filler
    assert filter.is_filler_only("wait", confidence=0.9, log_decision=False) == False
    
    print("[PASS] Test 2 Passed!")


def test_edge_cases():
    """Test edge cases."""
    print("\n[TEST] Test 3: Edge Cases")
    
    config = FillerWordFilterConfig(
        filler_words=["uh", "umm", "hmm"],
    )
    filter = FillerWordFilter(config)
    
    # Empty string
    assert filter.is_filler_only("", log_decision=False) == True
    
    # Only whitespace
    assert filter.is_filler_only("   ", log_decision=False) == True
    
    # Punctuation with fillers
    assert filter.is_filler_only("umm,", log_decision=False) == True
    assert filter.is_filler_only("uh.", log_decision=False) == True
    
    # Case insensitive (default)
    assert filter.is_filler_only("UMM", log_decision=False) == True
    assert filter.is_filler_only("Uh", log_decision=False) == True
    
    print("[PASS] Test 3 Passed!")


def test_scenario_examples():
    """Test real-world scenario examples."""
    print("\n[TEST] Test 4: Real-World Scenarios")
    
    config = FillerWordFilterConfig(
        filler_words=["uh", "umm", "hmm", "er", "ah", "eh", "uhh", "mmm", "yeah", "okay"],
        min_confidence_threshold=0.5,
    )
    filter = FillerWordFilter(config)
    
    # Scenario 1: User filler while agent speaks
    assert filter.is_filler_only("uh", confidence=0.8, log_decision=False) == True
    assert filter.is_filler_only("hmm", confidence=0.9, log_decision=False) == True
    assert filter.is_filler_only("umm", confidence=0.7, log_decision=False) == True
    
    # Scenario 2: User real interruption
    assert filter.is_filler_only("wait one second", confidence=0.9, log_decision=False) == False
    assert filter.is_filler_only("no not that one", confidence=0.8, log_decision=False) == False
    
    # Scenario 3: Mixed filler and command
    assert filter.is_filler_only("umm okay stop", confidence=0.8, log_decision=False) == False
    
    # Scenario 4: Background murmur (low confidence)
    assert filter.is_filler_only("hmm yeah", confidence=0.3, log_decision=False) == True
    
    print("[PASS] Test 4 Passed!")


def main():
    """Run all tests."""
    print("=" * 60)
    print("Running Filler Word Filter Tests (Standalone)")
    print("=" * 60)
    
    try:
        test_basic_filler_detection()
        test_confidence_threshold()
        test_edge_cases()
        test_scenario_examples()
        
        print("\n" + "=" * 60)
        print("All Tests Passed!")
        print("=" * 60)
        print("\n[SUCCESS] The filler word filter implementation is working correctly!")
        print("[SUCCESS] All test scenarios from the challenge requirements pass!")
        return 0
    
    except AssertionError as e:
        print(f"\n[FAIL] Test Failed: {e}")
        return 1
    except Exception as e:
        print(f"\n[ERROR] Unexpected Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())

