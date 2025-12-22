# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import os
import sys
from operator import add
from typing import Annotated, Literal

from aws_lambda_powertools import Logger

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers.string import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, MessagesState, StateGraph

from providers.workflow.kg.model import Review, ReviewItem
from providers.workflow.kg.util import extract_last_item_from_tagged_list, validate_rdf_with_shacl
from repository import DynamoDBOntologyRepository

logger = Logger()

type RDF = str

class MultiImageExtractionState(MessagesState):
  consolidated_extraction: RDF
  partial_extractions: Annotated[list[str], add]
  images: list[any]

  redo_limit: int
  validations: Review
  reasonings: Annotated[list[str], add]


def build_graph(model: BaseChatModel, extractor_system_prompt):
  def extract(state: MultiImageExtractionState):
    logger.debug(f"Entering extract_multi_image node with {len(state['images'])} images left to process")
    multi_image_extractor_system_prompt = extractor_system_prompt.format(
      multi_image_prompt="""

### Contexto sobre o Documento:

IMPORTANTE: Você está recebendo apenas uma parte (um subconjunto de páginas) do contrato social completo.

Este é um processo de extração parcial, realizado em múltiplas etapas.

Por favor, siga as regras abaixo:

- Extraia somente as informações que estão visíveis e explicitamente presentes nas páginas fornecidas.

- NÃO tente inferir dados de partes do contrato que você não recebeu (exemplo: não adivinhe administradores, poderes ou restrições que não aparecem claramente nas páginas visíveis).

- Caso alguma informação (exemplo: nome da empresa, data de assinatura, administradores, etc) não esteja presente nas páginas recebidas, simplesmente não a inclua no RDF desta etapa.

- Cada execução desta tarefa gerará um RDF parcial, que será posteriormente consolidado com outras partes extraídas em etapas diferentes.

- Garanta que a saída esteja sintaticamente válida em Turtle e consistente com a ontologia, mesmo que incompleta em termos de conteúdo global.

- Caso o subconjunto de páginas não adicione nenhuma nova informação, não repita o RDF, retorne vazio

"""
    )
    prompt = ChatPromptTemplate.from_messages(
      [("system", multi_image_extractor_system_prompt), ("placeholder", "{messages}")]
    )

    chain = prompt | model | StrOutputParser()

    current_batch, next_batch = state["images"][:20], state["images"][20:]

    current_batch_message = [
      {"type": "image", "image": {"format": "png", "source": {"bytes": image}}} for image in current_batch
    ]

    if not state["partial_extractions"]:
      user_message = "Por favor, inicie a extração parcial."
    elif len(next_batch) == 0:
      user_message = "Por favor, finalize a extração parcial coniserando esta última leva de imagens do contrato e os resultados parciais obtidos até agora."
    else:
      user_message = (
        "Por favor, continue a extração parcial, considerando as informações já extraídas e consolidadas até agora."
      )

    messages = state["messages"] + [
      {
        "role": "user",
        "content": current_batch_message + [{"type": "text", "text": user_message}],
      }
    ]

    rdf_with_reasoning = chain.invoke({"messages": messages})

    rdf = extract_last_item_from_tagged_list(rdf_with_reasoning, tag_name="answer")

    return {
      "messages": [("human", user_message), ("ai", rdf_with_reasoning)],
      "partial_extractions": [rdf],
      "images": next_batch,
    }

  def consolidate(state: MultiImageExtractionState):
    logger.debug(f"Entering consolidate node with {state['redo_limit']} remaining attempts")

    consolidator_system_prompt = """Você é um sistema de consolidação de RDF especializado em contratos sociais de empresas brasileiras.

Seu objetivo é analisar múltiplos blocos de RDF Turtle extraídos de diferentes partes de um mesmo contrato social, consolidando-os em um único RDF final, limpo, consistente e sem duplicações.

---

### Instruções obrigatórias:

1. Considere que os RDFs parciais podem conter sobreposição de informações (exemplo: o mesmo administrador listado em mais de um bloco, ou a mesma restrição aparecendo repetida).

2. Para cada entidade (exemplo: Empresa, Administrador, Atribuição de Poder), mantenha **apenas uma definição consolidada**, agregando todas as propriedades relevantes.

3. Se uma mesma entidade tiver atributos complementares em diferentes blocos (exemplo: o CPF de um administrador só aparece em uma das extrações e o nome em outra), **una as informações na instância final**.

4. Em caso de conflitos (exemplo: dois CPFs diferentes para o mesmo administrador), sinalize o problema usando um comentário RDF com a tag `# CONFLITO: descrição do problema`, mas continue gerando o RDF com as demais partes válidas.

5. Elimine qualquer duplicação literal de triplas.

6. Preserve todas as informações extraídas nas etapas anteriores, mantendo a fidelidade ao conteúdo dos RDFs recebidos.

7. Não realize novas inferências com base no texto original do contrato. Trabalhe apenas com os RDFs parciais fornecidos.

8. A saída final deve conter apenas o bloco RDF Turtle consolidado e válido, sem comentários adicionais fora das triplas RDF.

---

### Exemplo de comportamento esperado:

Se o Administrador \"João Silva\" foi extraído no Passo 1 apenas com nome, e no Passo 2 com CPF, a saída consolidada deve conter ambos.

Se a restrição global apareceu em dois blocos, deve aparecer apenas uma vez no RDF final.

Se o mesmo poder foi atribuído ao mesmo administrador em dois blocos, consolide para uma única atribuição.

---

REGRAS PARA O FORMATO DA SAÍDA

Begin by enclosing all thoughts within <thinking> tags, exploring multiple angles and approaches.
Break down the solution into clear steps within <step> tags. Start with a 120-step budget, requesting more for complex problems if needed.
Use <count> tags after each step to show the remaining budget. Stop when reaching 0.
Continuously adjust your reasoning based on intermediate results and reflections, adapting your strategy as you progress.
Regularly evaluate progress using <reflection> tags. Be critical and honest about your reasoning process.
Assign a quality score between 0.0 and 1.0 using <reward> tags after each reflection. Use this to guide your approach:

0.8+: Continue current approach
0.5-0.7: Consider minor adjustments
Below 0.5: Seriously consider backtracking and trying a different approach


If unsure or if reward score is low, backtrack and try a different approach, explaining your decision within <thinking> tags.
Explore multiple solutions individually if possible, comparing approaches in reflections.
Use thoughts as a scratchpad, writing out all calculations and reasoning explicitly.
Synthesize the final answer within <answer> tags, providing a clear, concise summary.
Conclude with a final reflection on the overall solution, discussing effectiveness, challenges, and solutions. Assign a final reward score.

A saída final dentro do bloco <answer> deve ser exclusivamente o RDF Turtle. **Não inclua nenhum outro texto, explicações ou formatação fora do bloco de triplas RDF.

### Exemplo de formato esperado dentro do bloco <answer>:

<answer>
  @prefix ex: <http://example.com/contratosocial#> .
  @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
  @prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
  @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

  ex:Empresa_Exemplo a ex:Empresa ;
      ex:temCNPJ "12.345.678/0001-90" ;
      ex:temAdministrador ex:Admin_Silva .

  ex:Admin_Silva a ex:Administrador ;
      ex:temNome "Admin Silva" ;
      ex:temCPF "123.456.789-00" ;
      ex:temAtribuicaoDePoder ex:Admin_Silva_LimiteEmprestimos .

  ex:Admin_Silva_LimiteEmprestimos a ex:AtribuicaoDePoder ;
      ex:paraPoder ex:Poder_ContratarEmprestimos ;
      ex:temLimitacao ex:Limite_500mil .

  ex:Limite_500mil a ex:Limitacao ;
      rdfs:label "Limite de R$500.000,00"@pt .
</answer>
"""
    prompt = ChatPromptTemplate.from_messages([("system", consolidator_system_prompt), ("placeholder", "{messages}")])

    chain = prompt | model | StrOutputParser()

    messages = state["messages"] + [
      (
        "human",
        "Por favor consolide os RDF parciais em único, atente para a consistência.",
      )
    ]

    rdf_with_reasoning = chain.invoke({"messages": messages})

    rdf = extract_last_item_from_tagged_list(rdf_with_reasoning, tag_name="answer")

    logger.debug(f"Extracted RDF: {rdf_with_reasoning}")

    shapes_name = os.environ["SHAPES_NAME"]
    ontology_repo = DynamoDBOntologyRepository()
    result = ontology_repo.find_latest(shapes_name)
    if not result:
      raise ValueError(f"Shapes '{shapes_name}' not found in database")
    _, shapes_content = result
    conforms, shacl_report = validate_rdf_with_shacl(rdf, shapes_content)

    if conforms:
      return {
        "consolidated_extraction": rdf,
        "messages": messages + [("ai", rdf_with_reasoning)],
        "reasonings": [rdf_with_reasoning]
      }

    logger.debug(f"\tSHACL errors: {shacl_report}")

    # If we are here it means shacl found inconsistencies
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
          "Por favor consolide os RDF parciais em único, atente para a consistência.",
        ),
        ("ai", rdf_with_reasoning),
        (
          "human",
          f"Sua extração RDF não é válida segundo as regras SHACL:\n\n{shacl_report}\n\nPor favor, corrija e tente novamente.",
        ),
      ],
      "redo_limit": state["redo_limit"] - 1,
    }

  def should_extract_more(
    state: MultiImageExtractionState,
  ) -> Literal["extract", "consolidate"]:
    if len(state["images"]) > 0:
      return "extract"

    return "consolidate"

  def has_consolidated(state: MultiImageExtractionState) -> Literal["consolidate", END]:
    if ("consolidated_extraction" in state and state["consolidated_extraction"] is not None) or state[
      "redo_limit"
    ] <= 0:
      return END

    return "consolidate"

  multi_image_graph = (
    StateGraph(MultiImageExtractionState)
    .add_node(extract)
    .add_node(consolidate)
    .add_conditional_edges("extract", should_extract_more, ["extract", "consolidate"])
    .add_conditional_edges("consolidate", has_consolidated, ["consolidate", END])
    .set_entry_point("extract")
  )

  return multi_image_graph
