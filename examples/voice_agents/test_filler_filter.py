"""
Simple test script to verify filler word filter functionality.

This script tests the core filtering logic without requiring a full LiveKit setup.
"""

import sys
sys.path.insert(0, "../../livekit-agents")

from livekit.agents.voice import (
    FillerWordFilter,
    FillerWordFilterConfig,
    create_default_filter,
)


def test_basic_filler_detection():
    """Test basic filler word detection."""
    print("🧪 Test 1: Basic Filler Detection")
    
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
    
    print("✅ Test 1 Passed!")


def test_confidence_threshold():
    """Test confidence threshold filtering."""
    print("\n🧪 Test 2: Confidence Threshold")
    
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
    
    print("✅ Test 2 Passed!")


def test_default_filters():
    """Test default filter configurations."""
    print("\n🧪 Test 3: Default Filter Configurations")
    
    # English
    english_filter = create_default_filter(language="english")
    assert english_filter.is_filler_only("uh", log_decision=False) == True
    assert english_filter.is_filler_only("wait", log_decision=False) == False
    
    # Hindi
    hindi_filter = create_default_filter(language="hindi")
    assert hindi_filter.is_filler_only("haan", log_decision=False) == True
    assert hindi_filter.is_filler_only("wait", log_decision=False) == False
    
    # Mixed
    mixed_filter = create_default_filter(language="mixed")
    assert mixed_filter.is_filler_only("uh", log_decision=False) == True
    assert mixed_filter.is_filler_only("haan", log_decision=False) == True
    assert mixed_filter.is_filler_only("wait", log_decision=False) == False
    
    print("✅ Test 3 Passed!")


def test_extract_fillers():
    """Test filler extraction."""
    print("\n🧪 Test 4: Filler Extraction")
    
    filter = create_default_filter(language="english")
    
    fillers = filter.extract_fillers("umm I think uh maybe")
    assert "umm" in fillers
    assert "uh" in fillers
    
    fillers = filter.extract_fillers("wait a second")
    assert len(fillers) == 0
    
    print("✅ Test 4 Passed!")


def test_dynamic_update():
    """Test dynamic configuration updates."""
    print("\n🧪 Test 5: Dynamic Configuration Update")
    
    filter = create_default_filter(language="english")
    
    # Should detect "uh"
    assert filter.is_filler_only("uh", log_decision=False) == True
    
    # Update to only detect "hmm"
    new_config = FillerWordFilterConfig(filler_words=["hmm"])
    filter.update_config(new_config)
    
    # Should no longer detect "uh" as filler-only
    assert filter.is_filler_only("uh", log_decision=False) == False
    assert filter.is_filler_only("hmm", log_decision=False) == True
    
    print("✅ Test 5 Passed!")


def test_edge_cases():
    """Test edge cases."""
    print("\n🧪 Test 6: Edge Cases")
    
    filter = create_default_filter(language="english")
    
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
    
    print("✅ Test 6 Passed!")


def test_scenario_examples():
    """Test real-world scenario examples."""
    print("\n🧪 Test 7: Real-World Scenarios")
    
    filter = create_default_filter(
        language="english",
        additional_fillers=["yeah", "okay"],
        min_confidence_threshold=0.5,
    )
    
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
    
    print("✅ Test 7 Passed!")


def main():
    """Run all tests."""
    print("=" * 60)
    print("🚀 Running Filler Word Filter Tests")
    print("=" * 60)
    
    try:
        test_basic_filler_detection()
        test_confidence_threshold()
        test_default_filters()
        test_extract_fillers()
        test_dynamic_update()
        test_edge_cases()
        test_scenario_examples()
        
        print("\n" + "=" * 60)
        print("🎉 All Tests Passed!")
        print("=" * 60)
        return 0
    
    except AssertionError as e:
        print(f"\n❌ Test Failed: {e}")
        return 1
    except Exception as e:
        print(f"\n💥 Unexpected Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())

