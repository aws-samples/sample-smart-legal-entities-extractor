# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.
# Licensed under the Amazon Software License  http://aws.amazon.com/asl/

"""
Entity models for US corporate documents extraction (Certificate of Incorporation + Bylaws).
"""

from datetime import date
from enum import Enum
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field, computed_field

T = TypeVar("T")


class Source(BaseModel):
  article: str = Field(..., description="Article, section, or page of the document source.")
  excerpt: str | None = Field(None, description="Verbatim transcription from the source.")
  rationale: str = Field(..., description="Justification for the extraction. MUST be written in English.")


class ValueWithSource(BaseModel, Generic[T]):
  value: T = Field(..., description="Extracted value.")
  source: Source = Field(..., description="Source of the extracted information.")


class CertificateOfIncorporation(BaseModel):
  filing_date: ValueWithSource[date] = Field(..., description="Date the certificate was filed with the state")


class LimitationType(str, Enum):
  REQUIRES_PRIOR_APPROVAL = "Requires prior approval"
  REQUIRES_COSIGNATURE = "Requires co-signature"
  TOTAL_PROHIBITION = "Total prohibition"
  TIME_LIMITED = "Time limited"
  OTHER = "Other"


class GovernanceRestrictionType(str, Enum):
  SHAREHOLDERS_MEETING = "Shareholders Meeting"
  BOARD_MEETING = "Board Meeting"
  BOARD_OF_DIRECTORS = "Board of Directors"
  GENERAL_ASSEMBLY = "General Assembly"
  OTHER = "Other"


class SignatureComposition(str, Enum):
  TWO_OR_MORE_OFFICERS = "Two or more Officers"
  PRESIDENT_PLUS_TREASURER = "President + Treasurer"
  OTHER_DESIGNATED_OFFICER = "Other Designated Officer"
  OTHER = "Other"


class Limitation(BaseModel):
  type: Literal[
    LimitationType.REQUIRES_PRIOR_APPROVAL,
    LimitationType.REQUIRES_COSIGNATURE,
    LimitationType.TOTAL_PROHIBITION,
    LimitationType.TIME_LIMITED,
    LimitationType.OTHER,
  ] = Field(..., description="Type of limitation on the power")
  description: str | None = Field(None, description="Detailed description (required if type is 'Other')")
  limit_value: str | None = Field(None, description="Limit value if applicable. Example: '$500,000' or '12 months'")


class GovernanceRestriction(BaseModel):
  type: Literal[
    GovernanceRestrictionType.SHAREHOLDERS_MEETING,
    GovernanceRestrictionType.BOARD_MEETING,
    GovernanceRestrictionType.BOARD_OF_DIRECTORS,
    GovernanceRestrictionType.GENERAL_ASSEMBLY,
    GovernanceRestrictionType.OTHER,
  ] = Field(..., description="Type of governance restriction")
  description: str | None = Field(None, description="Additional description (required if type is 'Other')")
  minimum_signatures: int | None = Field(None, description="Minimum number of signatures required")
  signature_composition: (
    Literal[
      SignatureComposition.TWO_OR_MORE_OFFICERS,
      SignatureComposition.PRESIDENT_PLUS_TREASURER,
      SignatureComposition.OTHER_DESIGNATED_OFFICER,
      SignatureComposition.OTHER,
    ]
    | None
  ) = Field(None, description="Required signature composition")


class Power(BaseModel):
  name: str = Field(..., description="Name/description of the power as stated in the document")
  limitation: Limitation | None = Field(None, description="Specific limitation on this power, if any")
  governance_restrictions: list[GovernanceRestriction] = Field(
    default_factory=list, description="Governance restrictions applicable to this power."
  )


class Term(BaseModel):
  start_date: date | None = Field(None, description="Term start date, if available")
  end_date: date | None = Field(None, description="Term end date, if available")
  dates_not_found: bool = Field(False, description="Indicates term dates were not found in the document.")

  @computed_field
  @property
  def is_active(self) -> bool:
    today = date.today()
    if self.start_date and today < self.start_date:
      return False
    if self.end_date and today > self.end_date:
      return False
    return True


class Officer(BaseModel):
  full_name: str | None = Field(None, description="Full name of the officer, if known")
  title: ValueWithSource[str] = Field(..., description="Officer title (e.g., President, Secretary, Treasurer, Vice President). Do NOT include Directors - they are board members, not officers.")
  term: ValueWithSource[Term | None] = Field(None, description="Term of service")
  powers: list[ValueWithSource[Power]] = Field(default_factory=list, description="Powers assigned to this officer")
  default_governance_restriction: ValueWithSource[GovernanceRestriction] | None = Field(
    None, description="Default governance restriction for all powers of this officer."
  )


class Corporation(BaseModel):
  name: str = Field(..., description="Legal name of the corporation")
  ein: str | None = Field(None, description="Employer Identification Number (EIN)")
  state_of_incorporation: str | None = Field(None, description="State where incorporated")
  registered_address: str | None = Field(None, description="Registered office address")
  global_governance_restriction: ValueWithSource[GovernanceRestriction] | None = Field(
    None, description="Global governance restriction affecting all officers."
  )


class CorporationExtraction(BaseModel):
  corporation: Corporation
  certificate: CertificateOfIncorporation
  officers: list[Officer]
