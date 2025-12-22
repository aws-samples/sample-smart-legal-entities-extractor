#!/usr/bin/env python3
# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import os

import aws_cdk as cdk
from cdk_nag import AwsSolutionsChecks

from backend.backend_stack import BackendStack

app = cdk.App()

# Stack name from environment or default
stack_name = os.environ.get("STACK_NAME", "SmartLegalEntityExtractorBackendStack")

# Create main backend stack
main_backend_stack = BackendStack(app, stack_name)

# Add CDK-NAG security checks
cdk.Aspects.of(app).add(AwsSolutionsChecks())

# Synthesize the app
app.synth()
