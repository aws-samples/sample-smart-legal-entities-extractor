/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

export type Job = {
  id: string;
  s3_key: string;
  status: "RUNNING" | "SUCCEEDED" | "FAILED" | "TIMED_OUT" | "ABORTED" | "PENDING_REDRIVE";
  start_date: string;
  end_date: string;
  language?: string;
};

export type JobDetails = Job & {
  results: any; // Contract data structure extracted from the document
  reasoning: string; // LLM reasoning for the extraction
};

