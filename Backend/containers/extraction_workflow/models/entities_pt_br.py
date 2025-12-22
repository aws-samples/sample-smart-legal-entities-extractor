# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.
# Licensed under the Amazon Software License  http://aws.amazon.com/asl/

"""
Generic entities model for Articles of Incorporation extraction.
This version accepts any power name extracted from the document,
instead of a fixed list of banking-specific powers.
"""

from datetime import date
from enum import Enum
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field, computed_field

T = TypeVar("T")


class Fonte(BaseModel):
  fonte: str = Field(
    ...,
    description="Cláusula (ou página, ou seção, etc) do contrato fonte da informação extraída.",
  )
  trecho: str | None = Field(None, description="Transcrição, verbatim, da fonte da informação extraída.")
  justificativa: str = Field(
    ...,
    description="Justificativa ou descrição da fonte, ou do racional da inferência da informação extraída. DEVE ser escrita em português.",
  )


class ValorComReferencia(BaseModel, Generic[T]):
  valor: T = Field(..., description="Valor da informação extraída.")
  fonte: Fonte = Field(..., description="Fonte da informação extraída.")


class ContratoSocial(BaseModel):
  data_assinatura: ValorComReferencia[date] = Field(..., description="Data de assinatura do contrato social")


class TipoLimitacao(str, Enum):
  EXIGE_APROVACAO_PREVIA = "Exige aprovação prévia"
  EXIGE_ASSINATURA_OUTRO_CARGO = "Exige assinatura de outro cargo"
  VEDACAO_TOTAL = "Vedação total ao ato"
  PRAZO_LIMITADO = "Prazo Limitado"
  PRAZO_LIMITADO_SEM_VALOR_DEFINIDO = "PrazoLimitadoSemValorDefinido"
  OUTRO = "Outro"


class TipoRestricaoGovernanca(str, Enum):
  REUNIAO_SOCIOS = "Reunião de Sócios"
  REUNIAO_DIRETORIA = "Reunião de Diretoria"
  CONSELHO_ADMINISTRACAO = "Conselho de Administração"
  ASSEMBLEIA_GERAL = "Assembleia Geral"
  OUTRO = "Outro"


class ComposicaoAssinaturas(str, Enum):
  DOIS_OU_MAIS_DIRETORES = "Dois ou mais Diretores"
  DIRETOR_MAIS_PROCURADOR = "Diretor + Procurador"
  OUTRO_ADMINISTRADOR_NOMEADO = "Outro Administrador Nomeado"
  OUTRO = "Outro"


class Limitacao(BaseModel):
  tipo: Literal[
    TipoLimitacao.EXIGE_APROVACAO_PREVIA,
    TipoLimitacao.EXIGE_ASSINATURA_OUTRO_CARGO,
    TipoLimitacao.VEDACAO_TOTAL,
    TipoLimitacao.PRAZO_LIMITADO,
    TipoLimitacao.PRAZO_LIMITADO_SEM_VALOR_DEFINIDO,
    TipoLimitacao.OUTRO,
  ] = Field(..., description="Tipo de limitação aplicável ao poder")
  descricao: str | None = Field(
    None,
    description="Descrição detalhada da limitação (obrigatória se tipo for 'Outro')",
  )
  valor_limite: str | None = Field(
    None,
    description="Valor limite associado à limitação, se aplicável. Exemplo: 'R$500.000,00' ou '12 meses'",
  )


class RestricaoGovernanca(BaseModel):
  tipo: Literal[
    TipoRestricaoGovernanca.REUNIAO_SOCIOS,
    TipoRestricaoGovernanca.REUNIAO_DIRETORIA,
    TipoRestricaoGovernanca.CONSELHO_ADMINISTRACAO,
    TipoRestricaoGovernanca.ASSEMBLEIA_GERAL,
    TipoRestricaoGovernanca.OUTRO,
  ] = Field(..., description="Tipo de restrição de governança")
  descricao: str | None = Field(
    None,
    description="Descrição adicional (obrigatória se tipo for 'Outro')",
  )
  numero_minimo_assinaturas: int | None = Field(None, description="Número mínimo de assinaturas necessárias")
  composicao_assinaturas: (
    Literal[
      ComposicaoAssinaturas.DOIS_OU_MAIS_DIRETORES,
      ComposicaoAssinaturas.DIRETOR_MAIS_PROCURADOR,
      ComposicaoAssinaturas.OUTRO_ADMINISTRADOR_NOMEADO,
      ComposicaoAssinaturas.OUTRO,
    ]
    | None
  ) = Field(None, description="Composição necessária das assinaturas")


class Poder(BaseModel):
  nome: str = Field(..., description="Nome/descrição do poder extraído do contrato")
  limitacao: Limitacao | None = Field(None, description="Limitação específica aplicável a este poder, se houver")
  restricoes_governanca: list[RestricaoGovernanca] = Field(
    default_factory=list,
    description="Lista de restrições de governança aplicáveis a este poder.",
  )


class Mandato(BaseModel):
  data_inicio: date | None = Field(None, description="Data de início do mandato, se disponível")
  data_fim: date | None = Field(None, description="Data de término do mandato, se disponível")
  datas_mandato_nao_localizadas: bool = Field(
    False,
    description="Indica que as datas explícitas da vigência do mandato não foram encontradas no Contrato Social.",
  )

  @computed_field
  @property
  def esta_vigente(self) -> bool:
    today = date.today()
    data_inicio = self.data_inicio

    if isinstance(data_inicio, ValorComReferencia):
      data_inicio = data_inicio.valor

    if data_inicio and today < data_inicio:
      return False
    if self.data_fim and today > self.data_fim:
      return False
    return True


class Administrador(BaseModel):
  nome_completo: str = Field(..., description="Nome completo do administrador (conforme contrato)")
  cpf: str = Field(..., description="CPF do administrador")
  cargo: ValorComReferencia[str] = Field(
    None,
    description="Nome do cargo como descrito no contrato",
  )
  mandato: ValorComReferencia[Mandato | None] = Field(None, description="Período do mandato")
  poderes: list[ValorComReferencia[Poder]] = Field(
    default_factory=list, description="Lista de poderes atribuídos ao administrador"
  )
  restricao_governanca_padrao: ValorComReferencia[RestricaoGovernanca] | None = Field(
    None,
    description="Restrição de governança padrão aplicável a todos os poderes deste administrador.",
  )


class Empresa(BaseModel):
  nome: str = Field(..., description="Nome completo da empresa (conforme contrato social)")
  cnpj: str = Field(..., description="Número do CNPJ")
  endereco: str | None = Field(None, description="Endereço da empresa, se disponível")
  data_constituicao: ValorComReferencia[date] | None = Field(
    None, description="Data de constituição da empresa, se disponível"
  )
  restricao_governanca_global: ValorComReferencia[RestricaoGovernanca] | None = Field(
    None,
    description="Restrição de governança global que afeta todos os poderes de todos os administradores.",
  )


class AnalisePoderRepresentante(BaseModel):
  empresa: Empresa
  contrato: ContratoSocial
  administradores: list[Administrador]
