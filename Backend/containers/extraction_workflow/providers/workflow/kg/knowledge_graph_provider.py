# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import html
import io
import os
import sys
from collections.abc import Sequence
from enum import Enum
from operator import add
from pathlib import Path
from typing import Annotated, Literal

import boto3
from aws_lambda_powertools import Logger
from aws_xray_sdk.core import xray_recorder
from botocore.config import Config
from botocore.exceptions import ClientError
from langchain_aws import ChatBedrockConverse
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import ToolMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, MessagesState, StateGraph
from langgraph.types import Command

# Converting pdf to images
from PIL import Image
from pydantic import BaseModel
from pypdfium2 import PdfDocument
from rdflib.plugins.parsers.notation3 import BadSyntax

sys.path.append(".")

from models.entities_en import CorporationExtraction, Source, Term, ValueWithSource
from models.entities_pt_br import AnalisePoderRepresentante, Fonte, Mandato, ValorComReferencia
from repository import DynamoDBOntologyRepository

from providers.workflow.kg.model import Review, ReviewItem
from providers.workflow.kg.multi_image_extractor import MultiImageExtractionState
from providers.workflow.kg.multi_image_extractor import build_graph as build_multi_image_graph
from providers.workflow.kg.util import decompose_prompt, extract_last_item_from_tagged_list, validate_rdf_with_shacl
from providers.workflow.pydantic_validator import ValidationErrorExtractor
from providers.workflow.xray_langgraph_tracer import XRayTracer

AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
KMS_KEY_ID = os.environ.get("KMS_KEY_ID", None)
DEFAULT_ENTITY_EXTRACTION_MODEL_ID = "us.amazon.nova-2-lite-v1:0"
DEFAULT_ENTITY_EXTRACTION_MAX_TOKENS = 45_000
DEFAULT_LANGUAGE_DETECTION_MAX_TOKENS = 500
LANGUAGE_DETECTION_TASK = "LanguageDetection"
ENTITY_EXTRACTION_TASK = "EntityExtraction"

logger = Logger()


class ContractType(str, Enum):
  """Contract type enumeration."""
  US_INCORPORATION = "us_incorporation"
  BR_SOCIEDADE_LIMITADA = "br_sociedade_limitada"


class ExtractionState(MessagesState):
  extracted: any  # AnalisePoderRepresentante or CorporationExtraction based on language
  validations: Review
  redo_limit: int
  images: list[any]
  reasonings: Annotated[Sequence[str], add]


class ExtractionResult(BaseModel):
  results: dict  # Serialized extraction result
  reasoning: str
  contract_type: ContractType  # Contract type


def build_graph(
    reasoning_model: ChatBedrockConverse,
    model: BaseChatModel,
    extractor_system_prompt: str,
    reviewer_system_prompt: str,
    extraction_model: type[BaseModel],
    shapes_name: str,
):
  def extract(state: ExtractionState):
    logger.info(f"Starting extraction node (redo_limit: {state['redo_limit']})")
    logger.debug(f">>> Extract system prompt:\n{extractor_system_prompt}")

    prompt = ChatPromptTemplate.from_messages(
      [
        ("system", extractor_system_prompt.format(multi_image_prompt="\n")),
        ("placeholder", "{messages}"),
      ]
    )

    chain = prompt | reasoning_model
    llm_response = chain.invoke({"messages": state["messages"]})
    # Handle both string and list content from LLM
    content = llm_response.content
    logger.debug(f"LLM content type: {type(content)}, value: {content if isinstance(content, str) else f'list with {len(content)} items'}")

    if isinstance(content, list):
      llm_text_output = "".join(str(item.get("text", item)) if isinstance(item, dict) else str(item) for item in content)
    else:
      llm_text_output = content

    reasoning = llm_text_output

    # Log stop_reason to detect truncation (max_tokens reached)
    stop_reason = llm_response.response_metadata.get("stopReason", "unknown")
    logger.info(f"LLM stop_reason: {stop_reason}")
    if stop_reason == "max_tokens":
      logger.warning("LLM output may be truncated - max_tokens limit reached")

    rdf = extract_last_item_from_tagged_list(llm_text_output, tag_name="answer")
    rdf = html.unescape(rdf)  # Fix HTML-encoded characters from LLM output

    logger.debug(f">>> Reasoning:\n{reasoning}")
    logger.debug(f">>> Extracted RDF:\n{rdf}")
    logger.info(f"Extracted RDF content (length: {len(rdf) if rdf else 0} chars)")

    try:
      shapes_name = os.environ["SHAPES_NAME"]
      logger.info(f"Starting SHACL validation with shapes: {shapes_name}")
      ontology_repo = DynamoDBOntologyRepository()
      result = ontology_repo.find_latest(shapes_name)
      if not result:
        raise ValueError(f"Shapes '{shapes_name}' not found in database")
      _, shapes_content = result
      conforms, shacl_report = validate_rdf_with_shacl(rdf, shapes_content)
      logger.info(f"SHACL validation completed - Conforms: {conforms}")
    except BadSyntax as e:
      logger.info("RDF parsing error detected")
      logger.debug(f">>> RDF parsing error:\n{str(e)}")
      return {
        "validations": Review(
          is_valid=False,
          reason="RDF parsing error",
          errors=[ReviewItem(reason=str(e))],
        ),
        "messages": state["messages"]
                    + [
                      (
                        "human",
                        f"""Há um erro de sintaxe no RDF, verifique se há um sinal de aspas duplas em uma posição incorreta

            Exemplo incorreto:
            
            ```
            ex:trecho "e Joao Pestana ("Joao"), brasileiro, casado, empresário, nascido em Belo Horizonte/MG, em 19/01/1986, inscrito no CPF sob nº xxx.xxx.xxx-xx" ;
            ```

            Exemplo correto:

            ```
            ex:trecho "e Joao Pestana ('Joao'), brasileiro, casado, empresário, nascido em Belo Horizonte/MG, em 19/01/1986, inscrito no CPF sob nº xxx.xxx.xxx-xx" ;
            ```

            O erro retornado pela biblioteca de parsing foi: {str(e)}
            """,
                      )
                    ],
        "redo_limit": state["redo_limit"] - 1,
        "reasonings": [reasoning],
      }
    except Exception as e:
      if "ConjunctiveGraph" in str(e) or "dataset" in str(e):
        logger.debug(f">>> SPARQL/Graph error:\n{str(e)}")
        return {
          "validations": Review(
            is_valid=False,
            reason="Graph validation error",
            errors=[ReviewItem(reason=f"SPARQL validation failed: {str(e)}")],
          ),
          "messages": state["messages"]
                      + [
                        (
                          "human",
                          f"Erro na validação SPARQL do RDF. Verifique se o formato está correto.\n\nErro: {str(e)}"
                        )
                      ],
          "redo_limit": state["redo_limit"] - 1,
          "reasonings": [reasoning],
        }
      else:
        # we found an unspecified exception, let's just try and feed it back to the model
        logger.debug(f">>> Unknown RDF Graph validation error:\n{str(e)}")
        return {
          "validations": Review(
            is_valid=False,
            reason="RDF validation error",
            errors=[ReviewItem(reason=f"RDF validation failed: {str(e)}")],
          ),
          "messages": state["messages"]
                      + [
                        (
                          "human",
                          f"Houve um erro na validação do RDF. Verifique se o formato gerado está correto.\n\nErro: {str(e)}"
                        )
                      ],
          "redo_limit": state["redo_limit"] - 1,
          "reasonings": [reasoning],
        }

    if conforms:
      logger.info("Extraction node completed successfully - RDF is valid")
      return {
        "extracted": rdf,
        "redo_limit": state["redo_limit"] - 1,
        "messages": [("ai", llm_text_output)],
        "validations": None,
        "reasonings": [reasoning]
      }

    # If we are here it means shacl found inconsistencies
    logger.info("SHACL validation found inconsistencies, will retry extraction")
    return {
      "validations": Review(
        is_valid=False,
        reason="SHACL validation errors",
        errors=[ReviewItem(reason=line) for line in shacl_report.splitlines() if line.strip()],
      ),
      "messages": state["messages"]
                  + [
                    (
                      "human",
                      f"Sua extração RDF não é válida segundo as regras SHACL:\n\n{shacl_report}\n\nPor favor, corrija e tente novamente.",
                    )
                  ],
      "redo_limit": state["redo_limit"] - 1,
      "reasonings": [reasoning],
    }

  def validate(state: ExtractionState):
    logger.info(f"Starting validation node (redo_limit: {state['redo_limit']})")
    logger.debug("Entering validate node")

    # Convert AI messages to human messages to avoid Nova assistant prefill issue
    # Nova doesn't support assistant prefill with tool calling
    # IMPORTANT: Skip messages that contain tool calls/uses as Nova doesn't allow
    # user messages with tool uses. Also skip corresponding ToolMessage responses.
    messages = []
    skip_next_tool_message = False

    for msg in state["messages"]:
      # Skip ToolMessage if previous AI message had tool calls
      if skip_next_tool_message and isinstance(msg, ToolMessage):
        skip_next_tool_message = False
        continue

      # Skip AI messages that have tool_calls (from structured output)
      if hasattr(msg, "type") and msg.type == "ai":
        if hasattr(msg, "tool_calls") and msg.tool_calls:
          # Skip this message and mark to skip the next ToolMessage
          skip_next_tool_message = True
          continue
        messages.append(("human", msg.content))
      elif isinstance(msg, tuple) and msg[0] == "ai":
        messages.append(("human", msg[1]))
      else:
        messages.append(msg)

    prompt = ChatPromptTemplate.from_messages([("system", reviewer_system_prompt), ("placeholder", "{messages}")])

    chain = prompt | model.with_structured_output(extraction_model, include_raw=True)

    message_count = len(messages)
    logger.info(f"Invoking LLM for structured output validation (message count: {message_count})")
    logger.info("Waiting for Bedrock API response for validation (this may take several minutes)...")
    structured_extraction = chain.invoke({"messages": messages})
    logger.info("LLM validation response received")

    if not structured_extraction["parsing_error"]:
      extraction = structured_extraction["parsed"]
      logger.info("Validation node completed successfully - structured extraction is valid")
      return {
        "extracted": extraction,
        "redo_limit": state["redo_limit"] - 1,
        "messages": [("ai", str(extraction))],
        "validations": Review(is_valid=True, errors=[], reason="Valid"),
      }

    logger.info("Pydantic validation errors detected, will retry")
    validator = ValidationErrorExtractor()
    errors = validator.extract_validation_errors(structured_extraction["parsing_error"])
    if errors:
      formatted_message = validator.format_for_llm_feedback(errors)
      tool_message = ToolMessage(
        content=f"A extração estruturada dos dados falhou, por favor tente novamente atentando ao seguinte erro:\n{formatted_message}",
        tool_call_id=structured_extraction["raw"].tool_calls[0]["id"],
      )
      return {
        "validations": Review(is_valid=False, reason="Pydantic validation errors", errors=[]),
        "messages": state["messages"]
                    + [
                      structured_extraction["raw"],
                      tool_message,
                      (
                        "human",
                        "Sua tentativa de extrair os dados falhou, por favor retente considerando o formato correto.",
                      ),
                    ],
        "redo_limit": state["redo_limit"] - 1,
      }

  def apply_business_rules(state: ExtractionState):
    # TODO: this might get messy, so consider extracting to a separate file for
    #  better organization. Maybe create a Rule Prototcol that has a single
    #  method called apply that takes in an AnalisePoderRepresentante and
    #  returns a modified version.

    logger.info("Starting business rules application")
    logger.debug("Entering apply_business_rules node")
    extracted = state["extracted"]

    # PT-BR specific rules (AnalisePoderRepresentante)
    if isinstance(extracted, AnalisePoderRepresentante):
      # Rule #1: when the mandate is missing, we should use the contract's signing date
      contract_signature_date = extracted.contrato.data_assinatura.valor
      for admin in extracted.administradores:
        fonte = Fonte(
          fonte="Data de assinatura do contrato",
          justificativa="Uma vigência explícita não foi encontrada, portanto a data de assinatura do contrato foi utilizada.",
        )
        if admin.mandato.valor is None:
          admin.mandato = ValorComReferencia(
            valor=Mandato(data_inicio=contract_signature_date, datas_mandato_nao_localizadas=True),
            fonte=fonte,
          )
        elif admin.mandato.valor.data_inicio is None:
          admin.mandato.valor.data_inicio = contract_signature_date
          admin.mandato.valor.datas_mandato_nao_localizadas = True
          admin.mandato.fonte = fonte

      # Apply governance restrictions to extracted powers
      for admin in extracted.administradores:
        for power_with_reference in admin.poderes:
          # If admin has a default restriction, apply it
          if admin.restricao_governanca_padrao:
            power_with_reference.valor.restricoes_governanca.append(admin.restricao_governanca_padrao.valor)

          # Optionally apply global governance restriction
          if extracted.empresa.restricao_governanca_global:
            power_with_reference.valor.restricoes_governanca.append(extracted.empresa.restricao_governanca_global.valor)

    # EN specific rules (CorporationExtraction)
    elif isinstance(extracted, CorporationExtraction):
      # Rule #1: when the term is missing, use the certificate's filing date
      filing_date = extracted.certificate.filing_date.value
      for officer in extracted.officers:
        source = Source(
          article="Certificate filing date",
          rationale="Explicit term dates not found, using certificate filing date.",
        )
        if officer.term is None or officer.term.value is None:
          officer.term = ValueWithSource(
            value=Term(start_date=filing_date, dates_not_found=True),
            source=source,
          )
        elif officer.term.value.start_date is None:
          officer.term.value.start_date = filing_date
          officer.term.value.dates_not_found = True
          officer.term.source = source

      # Apply governance restrictions to extracted powers
      for officer in extracted.officers:
        for power_with_source in officer.powers:
          if officer.default_governance_restriction:
            power_with_source.value.governance_restrictions.append(officer.default_governance_restriction.value)
          if extracted.corporation.global_governance_restriction:
            power_with_source.value.governance_restrictions.append(extracted.corporation.global_governance_restriction.value)

    logger.info("Business rules application completed")
    return {"extracted": extracted}

  def has_shacl_violations(state: ExtractionState) -> Literal["extract", "validate"]:
    if state["validations"] and not state["validations"].is_valid and state["redo_limit"] > 0:
      return "extract"
    else:
      return "validate"

  def has_validation_errors(
      state: ExtractionState,
  ) -> Literal["validate", "apply_business_rules"]:
    if (len(state["validations"].errors) > 0 or not state["validations"].is_valid) and state["redo_limit"] > 0:
      return "validate"  # re-validate with pydantic errors as feedback
    else:
      return "apply_business_rules"  # proceed to applying business rules

  extract_multi = build_multi_image_graph(model, extractor_system_prompt).compile()

  def check_num_images(
      state: ExtractionState,
  ) -> Command[Literal["extract", "extract_multi_images"]]:
    if len(state["images"]) <= 20:
      messages = [
        {
          "role": "user",
          "content": [
                       {"type": "image", "image": {"format": "jpeg", "source": {"bytes": image}}} for image in
                       state["images"]
                     ]
                     + [{"type": "text", "text": "Por favor, inicie a extração."}],
        }
      ]

      return Command(goto="extract", update={"messages": messages})

    return Command(goto="extract_multi_images")

  def extract_multi_images(state: ExtractionState):
    logger.info(f"Starting multi-image extraction for {len(state['images'])} images")
    response: MultiImageExtractionState = extract_multi.invoke(
      {"images": state["images"], "redo_limit": 3, "messages": [], "validations": None}
    )
    logger.info("Multi-image extraction completed")

    return {
      "extracted": response["consolidated_extraction"],
      "messages": response["messages"],
      "validations": None,
      "reasonings": response["reasonings"]
    }

  graph = (
    StateGraph(ExtractionState)
    .add_node(check_num_images)
    .add_node(extract_multi_images)
    .add_node(extract)
    .add_node(validate)
    .add_node(apply_business_rules)
    .add_edge("extract_multi_images", "validate")
    .add_conditional_edges("extract", has_shacl_violations, ["extract", "validate"])
    .add_conditional_edges("validate", has_validation_errors, ["validate", "apply_business_rules"])
    .add_edge("apply_business_rules", END)
    .set_entry_point("check_num_images")
  )

  return graph.compile()


@xray_recorder.capture("pdf_to_images")
def pdf_to_images(pdf_path):
  logger.info("Starting PDF to images conversion")
  logger.debug(f"Extracting images from {pdf_path}...")
  images: list[Image.Image] = []

  pdf = PdfDocument(str(pdf_path))
  page_count = len(pdf)
  logger.info(f"Processing {page_count} pages from PDF")

  for page in pdf:
    bitmap = page.render(scale=2)  # You can adjust scale for better OCR quality
    pil_image = bitmap.to_pil()
    rgb_image = pil_image.convert("RGB")
    images.append(rgb_image)

  image_bytes_list = []
  for img in images:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=70, optimize=True)
    buf.seek(0)
    image_bytes_list.append(buf.read())

  logger.info(f"PDF conversion completed - generated {len(image_bytes_list)} images")
  logger.debug(f"Done images from {pdf_path}.")

  return image_bytes_list


def get_model_info(model_id: str, region_name: str) -> str:
  """Get provider from inference profile or infer from model_id. Returns provider string."""
  try:
    bedrock = boto3.client("bedrock", region_name=region_name)
    profile_info = bedrock.get_inference_profile(inferenceProfileIdentifier=model_id)
    profile_name = profile_info.get("inferenceProfileName", model_id)
    model_arns = [m["modelArn"] for m in profile_info.get("models", [])]
    model_ids = list(set(arn.split("/")[-1] for arn in model_arns))
    logger.info(f"Using Bedrock model: {profile_name} ({', '.join(model_ids)})")
    if model_ids and "." in model_ids[0]:
      return model_ids[0].split(".")[0]
  except ClientError as e:
    if e.response["Error"]["Code"] != "ResourceNotFoundException":
      logger.warning(f"Failed to get inference profile info: {e}")
    logger.info(f"Using Bedrock model: {model_id}")

  # Infer provider from model_id (e.g., "us.amazon.nova-2-lite-v1:0" → "amazon")
  parts = model_id.replace("us.", "").split(".")
  return parts[0] if parts else "amazon"


def run_for_document(*, prompt, options, document, extraction_model: type[BaseModel], language: str = "pt_br", shapes_name: str):
  config = options.get("config", {})

  model_id = config.get("model_id")
  region_name = config.get("region", "us-east-1")
  temperature = config.get("temperature", 0.0)
  max_tokens = config.get("max_tokens")

  (
    extractor_system_prompt_prefix,
    extractor_system_prompt_cot_patch,
    extractor_system_prompt_suffix,
    reviewer_system_prompt,
    _,
  ) = decompose_prompt(prompt)

  images = pdf_to_images(document)

  bedrock_runtime = boto3.client(
    "bedrock-runtime",
    config=Config(
      connect_timeout=180,
      region_name=region_name,
      read_timeout=180,
      retries={
        "max_attempts": 50,
        "mode": "adaptive",
      },
    ),
  )

  provider = get_model_info(model_id, region_name)

  reasoning_model = model = ChatBedrockConverse(
    client=bedrock_runtime,
    model=model_id,
    provider=provider,
    temperature=temperature,
    max_tokens=max_tokens,
  )

  logger.info(f"Building extraction workflow graph with {len(images)} images")

  workflow = build_graph(
    reasoning_model=reasoning_model,
    model=model,
    extractor_system_prompt=extractor_system_prompt_prefix
                            + extractor_system_prompt_cot_patch
                            + extractor_system_prompt_suffix,
    reviewer_system_prompt=reviewer_system_prompt,
    extraction_model=extraction_model,
    shapes_name=shapes_name,
  )

  logger.debug(f"{workflow.get_graph(xray=2).draw_mermaid()}")
  logger.info("Starting workflow execution")

  tracer = XRayTracer(service_name="extraction")

  response: ExtractionState = workflow.invoke(
    {
      "messages": [("human", "Por favor inicie a extração das informações.")],
      "redo_limit": 5,
      "validations": None,
      "images": images,
    },
    config={"callbacks": [tracer]},
  )

  logger.info("Workflow execution completed")
  logger.debug(response["extracted"])

  return response


# Model mapping by language
MODEL_MAP = {
  "en": CorporationExtraction,
  "pt_br": AnalisePoderRepresentante,
}

DEFAULT_LANGUAGE = "en"


def detect_language(pdf_path: str) -> str:
  """Detect document language from first page image using LLM."""
  from util.app_properties_manager import AppPropertiesManager

  logger.info(f"Auto-detecting language for: {pdf_path}")

  props = AppPropertiesManager()
  model_id = props.get_parameter("LanguageModelId", task_name=LANGUAGE_DETECTION_TASK, default=DEFAULT_ENTITY_EXTRACTION_MODEL_ID)
  max_tokens = int(props.get_parameter("MaxTokens", task_name=LANGUAGE_DETECTION_TASK, default=str(DEFAULT_LANGUAGE_DETECTION_MAX_TOKENS)))

  logger.info(f"Using LLM to detect language (model: {model_id})")

  images = pdf_to_images(pdf_path)

  prompt = """Analyze this document image and determine what language it is written in.

Think step by step inside <thinking> tags, then provide your answer inside <language> tags.
The answer must be exactly one word: English or Portuguese.

Example:
<thinking>I can see text in the document. The words appear to be...</thinking>
<language>English</language>"""

  bedrock = boto3.client("bedrock-runtime", region_name=AWS_REGION)
  response = bedrock.converse(
    modelId=model_id,
    messages=[{
      "role": "user",
      "content": [
        {"image": {"format": "jpeg", "source": {"bytes": images[0]}}},
        {"text": prompt}
      ]
    }],
    inferenceConfig={"maxTokens": max_tokens}
  )

  llm_response = response["output"]["message"]["content"][0]["text"]
  logger.debug(f"LLM response: {llm_response}")

  detected_text = extract_last_item_from_tagged_list(llm_response, "language").strip().lower()
  logger.info(f"Detected language: {detected_text}")

  if "portuguese" in detected_text or "português" in detected_text:
    return "pt_br"
  if "english" in detected_text or "inglês" in detected_text:
    return "en"

  logger.warning(f"Unexpected LLM response '{detected_text}', defaulting to 'en'")
  return "en"


def get_ontology_name(lang: str) -> str:
  return f"articles_incorporation_ontology_{lang}"


def get_shapes_name(lang: str) -> str:
  return f"articles_incorporation_shapes_{lang}"


def get_contract_type(lang: str) -> ContractType:
  """Map language to contract type."""
  mapping = {
    "en": ContractType.US_INCORPORATION,
    "pt_br": ContractType.BR_SOCIEDADE_LIMITADA
  }
  return mapping[lang]


def run_task(document_path: str) -> str:
  """
  This method is used by the ECS task to run actual tasks

  :param document_path: a local path within the container for a PDF file
  :return: serialized extraction response
  """
  document = Path(document_path)

  # Auto-detect language from document
  language = detect_language(document_path)

  extraction_model = MODEL_MAP[language]
  ontology_name = get_ontology_name(language)
  shapes_name = get_shapes_name(language)

  logger.info(f"Using ontology: {ontology_name}, shapes: {shapes_name}, model: {extraction_model.__name__} for language: {language}")

  # load the ontology from DynamoDB
  ontology_repo = DynamoDBOntologyRepository()
  result = ontology_repo.find_latest(ontology_name)
  if not result:
    raise ValueError(f"Ontology '{ontology_name}' not found in database")
  _, ontology = result

  # ATTENTION: this is a small hack to render the ontology with indentation on the prompt
  #  when we run evals, promptfoo uses nunjucks, which indents automatically, however jinja2
  #  does not do so, and we need to manually add indentation after the first line.
  ontology = "\n".join([f"  {line}" if linenum > 0 else line for linenum, line in enumerate(ontology.splitlines())])

  # load prompt from prompts folder
  from jinja2 import Environment, FileSystemLoader

  env = Environment(loader=FileSystemLoader("prompts"), autoescape=True)
  template = env.get_template("prompt_kg.yaml")
  prompt = template.render(ontology=ontology, language=language)

  # Get config from SSM (allows changing without redeploying)
  from util.app_properties_manager import AppPropertiesManager
  props = AppPropertiesManager()
  model_id = props.get_parameter("LanguageModelId", task_name=ENTITY_EXTRACTION_TASK, default=DEFAULT_ENTITY_EXTRACTION_MODEL_ID)
  max_tokens = int(props.get_parameter("MaxTokens", task_name=ENTITY_EXTRACTION_TASK, default=str(DEFAULT_ENTITY_EXTRACTION_MAX_TOKENS)))

  options = {
    "config": {
      "model_id": model_id,
      "region": "us-east-1",
      "temperature": 0.0,
      "max_tokens": max_tokens,
    }
  }

  execution_result = run_for_document(
    prompt=prompt,
    options=options,
    document=document,
    extraction_model=extraction_model,
    language=language,
    shapes_name=shapes_name,
  )

  logger.info("Serializing extraction results")
  response = ExtractionResult(
    results=execution_result["extracted"].model_dump(),
    reasoning=f"{'-' * 80}".join(execution_result["reasonings"]),
    contract_type=get_contract_type(language)
  )
  logger.info("Extraction task completed successfully")

  return response


def run(prompt: str, options: dict[str, any], context: dict[str, any]):
  """
  This method is used by promptfoo to evaluate our extraction
  """
  document = Path("tests/docs") / context["vars"]["pdf_document"]
  language = context["vars"].get("language", DEFAULT_LANGUAGE)
  extraction_model = MODEL_MAP.get(language, MODEL_MAP[DEFAULT_LANGUAGE])
  shapes_name = get_shapes_name(language)

  extraction = run_for_document(
    prompt=prompt,
    options=options,
    document=document,
    extraction_model=extraction_model,
    language=language,
    shapes_name=shapes_name,
  )["extracted"]

  return {"output": extraction.model_dump_json()}
