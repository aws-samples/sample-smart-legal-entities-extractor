# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import re
import unicodedata

from yaml import safe_load

from pyshacl import validate as validate_shacl
from rdflib import Graph, ConjunctiveGraph


def decompose_prompt(prompt: str):
  """Loads a yaml prompt and decomposes it into its multiple parts."""
  prompt = safe_load(prompt)

  return (
    prompt["extractor_system_prompt_prefix"],
    prompt["extractor_system_prompt_cot_patch"],
    prompt["extractor_system_prompt_suffix"],
    prompt["reviewer_system_prompt"],
    prompt["user_message"],
  )


def remove_accents(input_str):
  # Normalize the string by decomposing characters with accents
  nfkd_form = unicodedata.normalize("NFKD", input_str)
  # Filter out the non-ASCII characters (the accents)
  return "".join([c for c in nfkd_form if not unicodedata.combining(c)])


def extract_items_from_tagged_list(text, tag_name):
  opening_tag = f"<{tag_name}>"
  closing_tag = f"</{tag_name}>"

  regex = rf"{opening_tag}(.*?){closing_tag}"

  items = []
  for match in re.finditer(regex, text, re.DOTALL):
    finding = match.group(1).strip()

    # Find innermost nested opening tag, if any
    # To capture cases like where the model return something like:
    # alkjshdksajhdsakjd <tag> kjsdafkdjhf <tag> dsfkjsdfakjds </tag> dskjfhaksdjhfkdsjf

    innermost_tag_idx = finding.rfind(opening_tag)
    if innermost_tag_idx >= 0:
      finding = finding[innermost_tag_idx + len(opening_tag) :].strip()

    if finding:
      items.append(finding)

  return items


def extract_last_item_from_tagged_list(text, tag_name):
  items = extract_items_from_tagged_list(text, tag_name)

  return items[-1] if len(items) > 0 else ""


def validate_rdf_with_shacl(rdf_turtle: str, shacl_content: str):
  data_graph = ConjunctiveGraph()
  data_graph.parse(data=rdf_turtle, format="trig")

  shapes_graph = Graph()
  shapes_graph.parse(data=shacl_content, format="turtle")

  conforms, report_graph, report_text = validate_shacl(
    data_graph,
    shacl_graph=shapes_graph,
    inference="rdfs",
    debug=False,
  )

  return conforms, report_text
