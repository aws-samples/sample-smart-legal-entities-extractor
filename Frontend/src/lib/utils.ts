/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { ApiError } from "aws-amplify/api";
import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const getErrorMessage = (error: unknown): string => {
  let message: string;

  if (error instanceof ApiError) {
    if (error.response) {
      const { statusCode, body } = error.response;
      message = `Received ${statusCode} error response with payload: ${body}`;
    } else {
      message =
        "An error ocurred, but there was no response received from the server";
    }
  } else if (error instanceof Error) {
    message = error.message;
  } else if (error && typeof error === "object" && "message" in error) {
    message = String(error.message);
  } else if (typeof error === "string") {
    message = error;
  } else {
    message = "Unknown error";
  }

  return message;
};

/**
 * Simple function to extract filename from S3 key
 * Just takes the last part after the final slash
 */
export function s3KeyToFilename(s3Key: string): string {
  if (!s3Key) return "Document";
  
  // Get the last part after the final slash
  const parts = s3Key.split('/');
  return parts[parts.length - 1] || "Document";
}

/**
 * Format date-only strings (YYYY-MM-DD) to Brazilian format without timezone issues
 * For date strings that represent dates only (no time component)
 */
export function formatDateOnlyToBrazilian(dateStr: string): string {
  if (!dateStr) return '';
  try {
    // Parse date string manually to avoid timezone issues
    // Expected format: YYYY-MM-DD
    const dateParts = dateStr.split('-');
    if (dateParts.length === 3) {
      const year = parseInt(dateParts[0], 10);
      const month = parseInt(dateParts[1], 10);
      const day = parseInt(dateParts[2], 10);
      
      // Create date in local timezone to avoid UTC conversion
      const date = new Date(year, month - 1, day); // month is 0-indexed
      return date.toLocaleDateString('pt-BR');
    }
    
    // Fallback to original parsing if format is unexpected
    const date = new Date(dateStr);
    return date.toLocaleDateString('pt-BR');
  } catch {
    return dateStr; // Return original if parsing fails
  }
}

/**
 * Format datetime strings to Brazilian format with time
 * For datetime strings that include time components
 */
export function formatDateTimeToBrazilian(dateTimeStr: string): string {
  if (!dateTimeStr) return '';
  try {
    const date = new Date(dateTimeStr);
    return date.toLocaleString('pt-BR');
  } catch {
    return dateTimeStr; // Return original if parsing fails
  }
}
