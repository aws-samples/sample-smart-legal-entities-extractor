# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

from pydantic import BaseModel, Field


class ReviewItem(BaseModel):
  reason: str = Field(
    ...,
    description="Razão do Erro, por extenso, idealmente citando as partes do contrato que indicam a violação.",
  )


class Review(BaseModel):
  reason: str = Field(
    ...,
    description="Racional por trás da sua avaliação conforme as regras dadas incluindo ao final uma conclusão simples se é válido ou não.",
  )
  is_valid: bool = Field(False, description="Indica se a extração está válida de acordo com as regras.")
  errors: list[ReviewItem] = Field(
    default_factory=list,
    description="Lista com as revisões que indicam os problemas ou erros na extração de dados.",
  )
