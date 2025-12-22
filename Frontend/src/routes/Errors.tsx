/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { useRouteError, isRouteErrorResponse, Link } from "react-router";
import { useTranslation } from "react-i18next";
import { AlertCircle, Bug, Home } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import HeaderGradient from "@/components/HeaderGradient";

function errorMessage(error: unknown): string {
  if (isRouteErrorResponse(error)) {
    return `${error.status} - ${error.statusText}`;
  } else if (error instanceof Error) {
    return error.message;
  } else if (typeof error === "string") {
    return error;
  } else {
    console.error(error);
    return "Unknown error";
  }
}

export default function Errors() {
  const { t } = useTranslation();
  const routeError = useRouteError();
  const error = errorMessage(routeError);

  return (
    <div className="relative flex min-h-screen w-full flex-col items-center justify-center p-4">
      <HeaderGradient
        animate
        lightColors={["#ff6b6b", "#f06595", "#ff5da8", "#ff6b6b"]}
        darkColors={["#ff6b6b", "#f06595", "#ff5da8", "#ff6b6b"]}
        lightOpacity={100}
        darkOpacity={50}
        animationDuration={30}
        className="bg-red-50"
      />

      <div className="z-10 w-full max-w-xl overflow-hidden rounded-xl bg-white shadow-lg">
        <div className="flex flex-col items-center p-8 text-center">
          <div className="mb-4 rounded-full bg-red-100 p-3">
            <AlertCircle className="h-8 w-8 text-red-600" />
          </div>

          <h2 className="mb-2 text-2xl font-bold text-neutral-900">
            {t("errors.title")}
          </h2>

          <p className="mb-4 text-neutral-600">
            {t("errors.message")}
          </p>

          <div className="mb-4 w-full text-left">
            <p className="mb-2 text-sm font-medium text-neutral-500">
              Erro:{" "}
              <span className="rounded-sm bg-red-50 p-1 font-mono text-red-600">
                {error.split(" - ")[0]}
              </span>
            </p>

            <Accordion type="single" collapsible className="mt-4 w-full">
              <AccordionItem value="error-details" className="border-b-0">
                <AccordionTrigger className="mb-2 cursor-pointer rounded bg-neutral-100 p-2 py-2 text-xs font-medium text-neutral-700">
                  <div className="flex items-center gap-2 font-mono text-xs">
                    <Bug size={16} /> {t("errors.errorObject")}
                  </div>
                </AccordionTrigger>
                <AccordionContent>
                  <div className="w-full overflow-auto rounded-md bg-neutral-100 p-4">
                    <code className="whitespace-pre-wrap break-all text-xs text-red-600">
                      {JSON.stringify(routeError, null, 2)}
                    </code>
                  </div>
                </AccordionContent>
              </AccordionItem>
            </Accordion>
          </div>

          <Button variant="secondary" asChild className="mb-4">
            <Link to="/">
              <Home className="mr-2 h-4 w-4" />
              {t("errors.backHome")}
            </Link>
          </Button>
        </div>

        <div className="border-t border-neutral-200 px-8 py-4 text-center font-mono text-xs text-neutral-400">
          Built with ❤️ by AWS
        </div>
      </div>
    </div>
  );
}
