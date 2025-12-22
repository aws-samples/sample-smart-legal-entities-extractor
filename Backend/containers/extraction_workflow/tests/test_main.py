# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

from unittest.mock import patch

from extraction_workflow.main import handler


def test_import_handler():
  """Test that handler can be imported successfully."""
  assert callable(handler)


@patch("extraction_workflow.main.sleep")
def test_handler_execution(mock_sleep):
  """Test handler execution with mocked sleep to avoid waiting."""
  # Configure mock to raise KeyboardInterrupt after first call
  mock_sleep.side_effect = [None, KeyboardInterrupt]

  # Call handler and verify it runs without errors
  handler()

  # Verify sleep was called
  assert mock_sleep.call_count > 0
