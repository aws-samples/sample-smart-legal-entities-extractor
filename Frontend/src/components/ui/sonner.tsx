/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { Toaster as Sonner } from "sonner";

export function Toaster() {
  return (
    <Sonner
      position="top-right"
      toastOptions={{
        classNames: {
          toast: "bg-white border shadow-lg",
          title: "text-neutral-900",
          description: "text-neutral-500",
          success: "border-green-200",
          error: "border-red-200",
        },
      }}
    />
  );
}
