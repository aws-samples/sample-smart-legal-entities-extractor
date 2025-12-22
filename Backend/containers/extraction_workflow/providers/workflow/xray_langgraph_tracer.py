# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import json
from tempfile import NamedTemporaryFile
import time
from typing import Any, Dict
import sys

import boto3
from aws_xray_sdk.core import xray_recorder
from langchain_core.messages import BaseMessage
from langchain_core.tracers import BaseTracer
from langchain_core.tracers.schemas import Run

from aws_lambda_powertools import Logger

logger = Logger()


class XRayTracer(BaseTracer):
  """Custom tracer that sends traces to AWS X-Ray."""

  def __init__(self, service_name: str = "langchain-app", **kwargs):
    super().__init__(**kwargs)
    self.xray_client = boto3.client('xray')
    self.service_name = service_name
    self.traces = {}  # Store trace data temporarily

  def _persist_run(self, run: Run) -> None:
    """Called when a run is completed. This is where we send to X-Ray."""
    try:
      # Always use direct API calls to avoid daemon UDP limits
      current_segment = xray_recorder.current_segment()

      if current_segment:
        # Create remote subsegment with trace context (bypass daemon)
        self._create_remote_subsegment_for_run(run, current_segment)
      else:
        # No existing context - create new trace(s), splitting if necessary
        self._create_split_trace_for_run(run)

    except Exception as e:
      print(f"Failed to send trace to X-Ray: {e}")

  def _create_remote_subsegment_for_run(self, run: Run, parent_segment, parent_subsegment_id=None) -> str:
    """Create a remote subsegment using direct API calls (bypasses daemon)."""

    # Get trace context from parent
    trace_id = parent_segment.trace_id
    # Use parent_subsegment_id if provided (for nested runs), otherwise use main segment ID
    parent_id = parent_subsegment_id or parent_segment.id

    # Calculate timing
    start_time = run.start_time.timestamp() if run.start_time else time.time()
    end_time = run.end_time.timestamp() if run.end_time else time.time()

    # Create remote subsegment document
    clean_name = self._sanitize_segment_name(run.name or run.run_type)
    subsegment_name = f"{self.service_name}_{clean_name}"
    subsegment_id = self._generate_xray_segment_id()

    remote_segment_doc = {
      "name": subsegment_name,
      "id": subsegment_id,
      "trace_id": trace_id,
      "parent_id": parent_id,
      "start_time": start_time,
      "end_time": end_time,
      "type": "subsegment",
      "annotations": {
        "run_type": run.run_type,
        "run_id": str(run.id),
        "name": run.name or "unknown"
      },
      "metadata": {
        "langchain": {
          "inputs": self._sanitize_for_xray(run.inputs),
          "outputs": self._sanitize_for_xray(run.outputs) if run.outputs else None,
          "tags": run.tags or [],
          "extra": run.extra or {}
        }
      }
    }

    # Add error information if present
    if run.error:
      remote_segment_doc["error"] = True
      remote_segment_doc["fault"] = True
      remote_segment_doc["cause"] = {
        "exceptions": [{
          "message": str(run.error)[:500],
          "type": type(run.error).__name__ if hasattr(run.error, '__class__') else "Error"
        }]
      }

    # Check size and send
    segment_json = json.dumps(remote_segment_doc)
    if len(segment_json) > 60000:
      # If too large, create minimal subsegment
      remote_segment_doc["metadata"]["langchain"] = {
        "truncated": True,
        "reason": "Subsegment data too large",
        "run_type": run.run_type,
        "run_id": str(run.id)
      }

    # Send the remote subsegment via API (bypasses daemon)
    try:
      self.xray_client.put_trace_segments(
        TraceSegmentDocuments=[json.dumps(remote_segment_doc)]
      )
    except Exception as e:
      print(f"Failed to send remote subsegment to X-Ray: {e}")

    # Handle child runs recursively - use THIS subsegment as parent
    if hasattr(run, 'child_runs') and run.child_runs:
      for child_run in run.child_runs:
        self._create_remote_subsegment_for_run(child_run, parent_segment, subsegment_id)

    # Return the subsegment ID so it can be used as parent for children
    return subsegment_id

  def _create_split_trace_for_run(self, run: Run) -> None:
    """Create trace segments, splitting if necessary to stay under size limits."""

    # Generate shared trace ID for all segments
    trace_id = self._generate_xray_trace_id()

    # Create main segment with minimal data
    main_segment = self._create_main_segment(run, trace_id)

    # Check if main segment is too large
    main_segment_json = json.dumps(main_segment)
    if len(main_segment_json) > 60000:  # Leave buffer for 64KB limit
      # Split the main segment
      self._send_split_segments(run, trace_id)
    else:
      # Send as single segment
      self.xray_client.put_trace_segments(
        TraceSegmentDocuments=[main_segment_json]
      )

  def _create_main_segment(self, run: Run, trace_id: str) -> Dict[str, Any]:
    """Create main segment with minimal data to avoid size issues."""

    segment_id = self._generate_xray_segment_id()
    start_time = run.start_time.timestamp() if run.start_time else time.time()
    end_time = run.end_time.timestamp() if run.end_time else time.time()

    # Create minimal main segment
    segment_doc = {
      "name": self.service_name,
      "id": segment_id,
      "trace_id": trace_id,
      "start_time": start_time,
      "end_time": end_time,
      "service": {
        "name": self.service_name,
        "type": "langchain"
      },
      "annotations": {
        "run_type": run.run_type,
        "run_id": str(run.id),
        "name": run.name or "unknown"
      },
      "metadata": {
        "langchain": {
          "inputs": self._sanitize_for_xray(run.inputs),
          "outputs": self._sanitize_for_xray(run.outputs) if run.outputs else None,
          "error": str(run.error)[:500] if run.error else None,  # Truncate long errors
          "tags": run.tags or [],
          "extra": run.extra or {}
        }
      }
    }

    # Add error information if present
    if run.error:
      segment_doc["error"] = True
      segment_doc["cause"] = {
        "exceptions": [{
          "message": str(run.error)[:500],  # Truncate long error messages
          "type": type(run.error).__name__ if hasattr(run.error, '__class__') else "Error"
        }]
      }

    # Add subsegments for child runs (if not too many)
    if hasattr(run, 'child_runs') and run.child_runs and len(run.child_runs) <= 5:
      segment_doc["subsegments"] = [
        self._convert_child_run_to_subsegment(child_run, trace_id)
        for child_run in run.child_runs[:5]  # Limit to first 5
      ]

    return segment_doc

  def _send_split_segments(self, run: Run, trace_id: str) -> None:
    """Send run data as multiple segments to stay under size limits."""

    # Send main segment with minimal data
    main_segment = self._create_minimal_main_segment(run, trace_id)
    main_segment_id = main_segment["id"]

    self.xray_client.put_trace_segments(
      TraceSegmentDocuments=[json.dumps(main_segment)]
    )

    # Send inputs as separate subsegment if they exist and are large
    if run.inputs:
      self._send_data_subsegment(
        run.inputs, "inputs", trace_id, main_segment_id, run
      )

    # Send outputs as separate subsegment if they exist and are large
    if run.outputs:
      self._send_data_subsegment(
        run.outputs, "outputs", trace_id, main_segment_id, run
      )

    # Send child runs as separate subsegments
    if hasattr(run, 'child_runs') and run.child_runs:
      for i, child_run in enumerate(run.child_runs):
        self._send_child_run_subsegment(
          child_run, trace_id, main_segment_id, i
        )

  def _create_minimal_main_segment(self, run: Run, trace_id: str) -> Dict[str, Any]:
    """Create main segment with only essential data."""

    segment_id = self._generate_xray_segment_id()
    start_time = run.start_time.timestamp() if run.start_time else time.time()
    end_time = run.end_time.timestamp() if run.end_time else time.time()

    return {
      "name": self.service_name,
      "id": segment_id,
      "trace_id": trace_id,
      "start_time": start_time,
      "end_time": end_time,
      "service": {
        "name": self.service_name,
        "type": "langchain"
      },
      "annotations": {
        "run_type": run.run_type,
        "run_id": str(run.id),
        "name": run.name or "unknown",
        "split_trace": True  # Indicate this is a split trace
      },
      "metadata": {
        "langchain": {
          "summary": f"Split trace for {run.run_type}",
          "total_child_runs": len(run.child_runs) if hasattr(run, 'child_runs') and run.child_runs else 0
        }
      }
    }

  def _send_data_subsegment(self, data: Any, data_type: str, trace_id: str, parent_id: str, run: Run) -> None:
    """Send inputs/outputs as a separate subsegment."""

    sanitized_data = self._sanitize_for_xray(data)

    # Check if still too large after sanitization
    data_json = json.dumps(sanitized_data, default=str)
    if len(data_json) > 50000:  # Conservative limit
      sanitized_data = {
        "truncated": True,
        "reason": "Data too large even after sanitization",
        "original_size": len(data_json),
        "data_type": str(type(data))
      }

    subsegment = {
      "name": f"{self.service_name}_{data_type}",
      "id": self._generate_xray_segment_id(),
      "trace_id": trace_id,
      "parent_id": parent_id,
      "start_time": run.start_time.timestamp() if run.start_time else time.time(),
      "end_time": run.end_time.timestamp() if run.end_time else time.time(),
      "type": "subsegment",
      "annotations": {
        "data_type": data_type,
        "run_id": str(run.id)
      },
      "metadata": {
        "langchain": {
          data_type: sanitized_data
        }
      }
    }

    self.xray_client.put_trace_segments(
      TraceSegmentDocuments=[json.dumps(subsegment)]
    )

  def _send_child_run_subsegment(self, child_run: Run, trace_id: str, parent_id: str, index: int) -> None:
    """Send a child run as a separate subsegment."""

    # Clean the name for X-Ray compatibility
    raw_name = child_run.name or f"{child_run.run_type}_{index}"
    clean_name = self._sanitize_segment_name(raw_name)

    subsegment = {
      "name": f"{self.service_name}_{clean_name}",
      "id": self._generate_xray_segment_id(),
      "trace_id": trace_id,
      "parent_id": parent_id,
      "start_time": child_run.start_time.timestamp() if child_run.start_time else time.time(),
      "end_time": child_run.end_time.timestamp() if child_run.end_time else time.time(),
      "type": "subsegment",
      "annotations": {
        "run_type": child_run.run_type,
        "run_id": str(child_run.id),
        "child_index": index
      },
      "metadata": {
        "langchain": {
          "inputs": self._sanitize_for_xray(child_run.inputs),
          "outputs": self._sanitize_for_xray(child_run.outputs) if child_run.outputs else None,
        }
      }
    }

    if child_run.error:
      subsegment["error"] = True
      subsegment["fault"] = True

    # Check size before sending
    subsegment_json = json.dumps(subsegment)
    if len(subsegment_json) > 60000:
      # If still too large, create a minimal subsegment
      subsegment["metadata"]["langchain"] = {
        "truncated": True,
        "reason": "Child run data too large",
        "run_type": child_run.run_type
      }

    self.xray_client.put_trace_segments(
      TraceSegmentDocuments=[json.dumps(subsegment)]
    )

  def _convert_child_run_to_subsegment(self, run: Run, trace_id: str) -> Dict[str, Any]:
    """Convert a child run to an X-Ray subsegment."""

    start_time = run.start_time.timestamp() if run.start_time else time.time()
    end_time = run.end_time.timestamp() if run.end_time else time.time()

    subsegment = {
      "name": self._sanitize_segment_name(run.name or f"{run.run_type}_subsegment"),
      "id": self._generate_xray_segment_id(),
      "start_time": start_time,
      "end_time": end_time,
      "annotations": {
        "run_type": run.run_type,
        "run_id": str(run.id)
      },
      "metadata": {
        "langchain": {
          "inputs": self._sanitize_for_xray(run.inputs),
          "outputs": self._sanitize_for_xray(run.outputs) if run.outputs else None,
        }
      }
    }

    if run.error:
      subsegment["error"] = True
      subsegment["fault"] = True

    return subsegment

  def _sanitize_for_xray(self, data: Any) -> Any:
    """Sanitize data for X-Ray (only handle structured data, ignore serialized strings)."""
    if data is None:
      return None

    import copy
    data = copy.deepcopy(data)

    if isinstance(data, dict):
      for key, value in data.items():
        if key == "messages" and isinstance(value, list):
          # Only process if we have structured messages (not serialized strings)
          if self._has_structured_messages(value):
            data[key] = self._sanitize_structured_messages(value)
          else:
            # Skip serialized string messages entirely
            data[key] = "[skipped - serialized message strings]"
        elif isinstance(value, (dict, list)):
          data[key] = self._sanitize_for_xray(value)
    elif isinstance(data, list):
      for i, item in enumerate(data):
        if isinstance(item, (dict, list)):
          data[i] = self._sanitize_for_xray(item)

    try:
      json_str = json.dumps(data, default=str)
      if len(json_str) > 40000:  # 40KB limit
        return {"truncated": True, "original_size": len(json_str)}
      return json.loads(json_str)
    except Exception as e:
      return {"error": "Failed to serialize data", "type": str(type(data))}

  def _has_structured_messages(self, messages: list) -> bool:
    """Check if the messages list contains structured dictionaries vs serialized strings."""
    if not messages:
      return False

    # If first message is a dict with expected keys, treat as structured
    first_message = messages[0]
    return isinstance(first_message, dict) and any(key in first_message for key in ["role", "content", "type"])

  def _sanitize_structured_messages(self, messages: list) -> list:
    """Sanitize structured message dictionaries."""
    sanitized = []
    for message in messages[:5]:  # Limit to 5 messages
      if isinstance(message, dict):
        clean_message = {"role": message.get("role", "unknown")}
        if "content" in message and isinstance(message["content"], list):
          clean_content = []
          for content_item in message["content"][:3]:  # Limit content items
            if isinstance(content_item, dict):
              if content_item.get("type") in ["image", "document"]:
                clean_content.append({
                  "type": content_item["type"],
                  "truncated": True
                })
              elif content_item.get("type") == "text":
                text = str(content_item.get("text", ""))
                clean_content.append({
                  "type": "text",
                  "text": text[:200] + "..." if len(text) > 200 else text
                })
              else:
                clean_content.append(content_item)
          clean_message["content"] = clean_content
        elif "content" in message:
          # Simple string content
          content_str = str(message["content"])
          clean_message["content"] = content_str[:200] + "..." if len(content_str) > 200 else content_str
        sanitized.append(clean_message)
    return sanitized

  def _sanitize_segment_name(self, name: str) -> str:
    """Sanitize segment names for X-Ray compatibility."""
    import re

    # Replace problematic characters
    clean_name = name.replace("<", "_").replace(">", "_")
    clean_name = clean_name.replace("{", "_").replace("}", "_")
    clean_name = clean_name.replace("[", "_").replace("]", "_")
    clean_name = clean_name.replace(",", "_").replace(" ", "_")

    # Remove any other non-alphanumeric characters except underscore and hyphen
    clean_name = re.sub(r'[^a-zA-Z0-9_-]', '_', clean_name)
    clean_name = re.sub(r'_+', '_', clean_name).strip('_')

    # Ensure reasonable length
    if len(clean_name) > 50:
      clean_name = clean_name[:50]

    return clean_name if clean_name else "unknown"

  def _generate_xray_trace_id(self) -> str:
    """Generate a valid X-Ray trace ID."""
    import random
    timestamp = hex(int(time.time()))[2:]
    random_part = hex(random.getrandbits(96))[2:].zfill(24)
    return f"1-{timestamp}-{random_part}"

  def _generate_xray_segment_id(self) -> str:
    """Generate a valid X-Ray segment ID."""
    import random
    return hex(random.getrandbits(64))[2:].zfill(16)
