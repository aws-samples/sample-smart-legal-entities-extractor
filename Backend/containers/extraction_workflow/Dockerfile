# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

ARG BUILDPLATFORM="linux/amd64"
FROM --platform=${BUILDPLATFORM} python:3.13-slim

WORKDIR /app

RUN pip install --no-cache-dir poetry
COPY pyproject.toml poetry.lock* ./
RUN poetry config virtualenvs.create false && poetry install --only main --no-root

COPY extraction_workflow/ /app/extraction_workflow
COPY providers/ /app/providers
COPY models/ /app/models
COPY prompts/ /app/prompts
COPY repository/ /app/repository
COPY util/ /app/util

# Create a non-root user for security (optional but recommended)
RUN groupadd -r appuser && useradd -r -g appuser appuser
RUN chown -R appuser:appuser /app
USER appuser

CMD ["python", "-m", "extraction_workflow.main"]
