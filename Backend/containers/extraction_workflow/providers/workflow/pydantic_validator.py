# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import re
import traceback
from typing import Any, TypedDict

from pydantic_core import ErrorDetails, ValidationError


class CorrectionGuidance(TypedDict):
  error_type: str
  suggested_action: str
  expected_format: str
  example_fix: str


class ErrorDetail(TypedDict):
  field_path: str
  field_path_list: list[str]
  error_type: str
  message: str
  input_value: Any | None
  context: dict[str, Any]
  correction_guidance: CorrectionGuidance | None


class ValidationErrorExtractor:
  """Extract and format Pydantic validation errors for self-correction workflows."""

  @staticmethod
  def extract_validation_errors(exception: Exception) -> list[dict[str, Any]] | None:
    """Extract validation errors from any exception in the chain."""

    # Direct ValidationError check
    if isinstance(exception, ValidationError):
      return ValidationErrorExtractor._format_pydantic_errors(exception.errors())

    # Walk the exception chain
    current_exception = exception
    while current_exception is not None:
      if isinstance(current_exception, ValidationError):
        return ValidationErrorExtractor._format_pydantic_errors(current_exception.errors())

      # Check both __cause__ and __context__
      next_exception = getattr(current_exception, "__cause__", None)
      if next_exception is None:
        next_exception = getattr(current_exception, "__context__", None)
      current_exception = next_exception  # type: ignore

    # Fallback: parse from traceback string
    return ValidationErrorExtractor._parse_from_traceback(exception)

  @staticmethod
  def _format_pydantic_errors(errors: list[ErrorDetails]) -> list[dict[str, Any]]:
    """Format Pydantic errors into a consistent structure."""
    formatted_errors = []

    for error in errors:
      formatted_error = {
        "field_path": ".".join(str(loc) for loc in error.get("loc", [])),
        "field_path_list": list(error.get("loc", [])),
        "error_type": error.get("type", "unknown"),
        "message": error.get("msg", ""),
        "input_value": error.get("input"),
        "context": error.get("ctx", {}),
      }

      # Add specific guidance based on error type
      formatted_error["correction_guidance"] = ValidationErrorExtractor._get_correction_guidance(formatted_error)

      formatted_errors.append(formatted_error)

    return formatted_errors

  @staticmethod
  def _parse_from_traceback(exception: Exception) -> list[ErrorDetail] | None:
    """Parse validation errors from traceback string as fallback."""
    tb_str = "".join(traceback.format_exception(type(exception), exception, exception.__traceback__))

    # Pattern for your specific error format
    validation_pattern = r"pydantic_core\._pydantic_core\.ValidationError: (\d+) validation error[^:]*\n([^:]+)\n\s+(.+?)(?=\n\s*For further information|\n\s*$)"

    match = re.search(validation_pattern, tb_str, re.DOTALL)
    if not match:
      return None

    error_count = int(match.group(1))
    field_path = match.group(2).strip()
    error_message = match.group(3).strip()

    # Extract additional details from error message
    input_match = re.search(r"input_value='([^']*)'", error_message)
    type_match = re.search(r"\[type=([^,\]]+)", error_message)

    error: ErrorDetail = {
      "field_path": field_path,
      "field_path_list": field_path.split("."),
      "error_type": type_match.group(1) if type_match else "unknown",
      "message": error_message,
      "input_value": input_match.group(1) if input_match else None,
      "context": {},
      "correction_guidance": None,
    }

    error["correction_guidance"] = ValidationErrorExtractor._get_correction_guidance(error)

    return [error]

  @staticmethod
  def _get_correction_guidance(error: ErrorDetail) -> CorrectionGuidance:
    """Generate specific guidance for different error types."""
    error_type = error["error_type"]

    guidance: CorrectionGuidance = {
      "error_type": error_type,
      "suggested_action": "",
      "expected_format": "",
      "example_fix": "",
    }

    if error_type == "enum":
      # Extract allowed values from message
      enum_match = re.search(r"Input should be (.+?) \[type=enum", error["message"])
      if enum_match:
        allowed_values = enum_match.group(1)
        guidance.update(
          {
            "suggested_action": "Use one of the allowed enum values",
            "expected_format": f"One of: {allowed_values}",
            "example_fix": f'Replace "{error["input_value"]}" with one of the allowed values',
          }
        )

    elif error_type == "missing":
      guidance.update(
        {
          "suggested_action": "Provide the required field",
          "expected_format": "Field must be present and not null",
          "example_fix": f'Add the missing field: {error["field_path"]}',
        }
      )

    elif error_type == "string_type":
      guidance.update(
        {
          "suggested_action": "Ensure value is a string",
          "expected_format": "String value",
          "example_fix": f'Convert {error["input_value"]} to string format',
        }
      )

    elif error_type == "int_type":
      guidance.update(
        {
          "suggested_action": "Ensure value is an integer",
          "expected_format": "Integer value",
          "example_fix": f'Convert {error["input_value"]} to integer format',
        }
      )

    return guidance

  @staticmethod
  def format_for_llm_feedback(errors: list[dict[str, Any]]) -> str:
    """Format validation errors for LLM self-correction."""
    if not errors:
      return "No validation errors found."

    feedback_parts = ["VALIDATION ERRORS DETECTED:", "Please correct the following issues in your response:\n"]

    for i, error in enumerate(errors, 1):
      feedback_parts.extend(
        [
          f"Error {i}:",
          f"  Field: {error['field_path']}",
          f"  Problem: {error['message']}",
          f"  Your input: {error['input_value']}",
          f"  Required format: {error['correction_guidance']['expected_format']}",
          f"  Action needed: {error['correction_guidance']['suggested_action']}",
          "",
        ]
      )

    return "\n".join(feedback_parts)
