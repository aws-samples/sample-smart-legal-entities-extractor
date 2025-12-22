"""Unit tests for AppPropertiesManager."""

import pytest
from unittest.mock import MagicMock, patch


class TestAppPropertiesManager:
    """Tests for AppPropertiesManager."""

    @pytest.fixture
    def mock_ssm(self):
        """Create mock SSM client."""
        with patch("boto3.client") as mock_client:
            mock_ssm = MagicMock()
            mock_client.return_value = mock_ssm
            # Set up ParameterNotFound exception
            mock_ssm.exceptions.ParameterNotFound = Exception
            yield mock_ssm

    def test_get_parameter_returns_global_value(self, mock_ssm):
        """Test getting a global parameter."""
        from containers.extraction_workflow.util.app_properties_manager import AppPropertiesManager

        mock_ssm.get_parameter.return_value = {"Parameter": {"Value": "us.amazon.nova-pro-v1:0"}}

        manager = AppPropertiesManager(region="us-east-1")
        result = manager.get_parameter("LanguageModelId")

        assert result == "us.amazon.nova-pro-v1:0"
        mock_ssm.get_parameter.assert_called_with(Name="/SmartLegalEntityExtractor/LanguageModelId")

    def test_get_parameter_with_task_override(self, mock_ssm):
        """Test task-specific parameter takes precedence."""
        from containers.extraction_workflow.util.app_properties_manager import AppPropertiesManager

        mock_ssm.get_parameter.return_value = {"Parameter": {"Value": "task-specific-model"}}

        manager = AppPropertiesManager(region="us-east-1")
        result = manager.get_parameter("LanguageModelId", task_name="Extraction")

        assert result == "task-specific-model"
        mock_ssm.get_parameter.assert_called_with(Name="/SmartLegalEntityExtractor/Extraction/LanguageModelId")

    def test_get_parameter_falls_back_to_global(self, mock_ssm):
        """Test fallback to global when task-specific not found."""
        from containers.extraction_workflow.util.app_properties_manager import AppPropertiesManager

        # First call (task-specific) raises ParameterNotFound, second (global) succeeds
        mock_ssm.get_parameter.side_effect = [
            mock_ssm.exceptions.ParameterNotFound(),
            {"Parameter": {"Value": "global-model"}},
        ]

        manager = AppPropertiesManager(region="us-east-1")
        result = manager.get_parameter("LanguageModelId", task_name="Extraction")

        assert result == "global-model"

    def test_get_parameter_returns_default(self, mock_ssm):
        """Test default value when parameter not found."""
        from containers.extraction_workflow.util.app_properties_manager import AppPropertiesManager

        mock_ssm.get_parameter.side_effect = mock_ssm.exceptions.ParameterNotFound()

        manager = AppPropertiesManager(region="us-east-1")
        result = manager.get_parameter("MissingParam", default="default-value")

        assert result == "default-value"

    def test_get_parameter_raises_when_not_found_and_no_default(self, mock_ssm):
        """Test ValueError raised when parameter not found and no default."""
        from containers.extraction_workflow.util.app_properties_manager import AppPropertiesManager

        mock_ssm.get_parameter.side_effect = mock_ssm.exceptions.ParameterNotFound()

        manager = AppPropertiesManager(region="us-east-1")

        with pytest.raises(ValueError, match="Parameter MissingParam not found"):
            manager.get_parameter("MissingParam")
