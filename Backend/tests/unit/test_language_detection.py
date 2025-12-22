# Licensed under the MIT License.
"""Tests for language detection functionality."""

import re


def _extract_from_tag(text: str, tag_name: str) -> str:
    """Extract content from XML-like tags (simplified version for testing)."""
    pattern = rf"<{tag_name}>(.*?)</{tag_name}>"
    matches = re.findall(pattern, text, re.DOTALL)
    return matches[-1].strip() if matches else ""


def test_extracts_portuguese_from_llm_response():
    llm_response = """<thinking>I can see text in the document. The words "Contrato Social" and "República Federativa do Brasil" indicate this is Portuguese.</thinking>
<language>Portuguese</language>"""
    
    detected = _extract_from_tag(llm_response, "language").lower()
    assert "portuguese" in detected


def test_extracts_english_from_llm_response():
    llm_response = """<thinking>The document contains words like "Certificate of Incorporation" and "Delaware" which are English.</thinking>
<language>English</language>"""
    
    detected = _extract_from_tag(llm_response, "language").lower()
    assert "english" in detected
