# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

from .ontology_repository import OntologyRepository
from .dynamodb_ontology_repository import DynamoDBOntologyRepository

__all__ = ["OntologyRepository", "DynamoDBOntologyRepository"]
