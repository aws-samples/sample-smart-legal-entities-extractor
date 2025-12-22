/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import "@/lib/i18n"; // Initialize i18n before other imports

import { Authenticator, useAuthenticator } from "@aws-amplify/ui-react";
import React, { useMemo } from "react";
import ReactDOM from "react-dom/client";
import { RouterProvider, createBrowserRouter } from "react-router";

import "@/styles/index.css";

import Error from "@/routes/Errors";
import Home from "@/routes/Home";
import Jobs from "@/routes/Job";
import Root from "@/routes/Root";
import { Toaster } from "@/components/ui/sonner";

function createRouter() {
  return createBrowserRouter([
    {
      path: "/",
      element: <Root />,
      errorElement: <Error />,
      children: [
        { index: true, element: <Home /> },
        { path: "jobs/:jobId", element: <Jobs /> },
      ],
    },
  ]);
}

function AuthenticatedApp() {
  const { authStatus } = useAuthenticator((context) => [context.authStatus]);

  const router = useMemo(() => {
    if (authStatus === "authenticated") {
      return createRouter();
    }
    return null;
  }, [authStatus]);

  if (authStatus !== "authenticated") {
    return <Authenticator hideSignUp={true} />;
  }

  return <RouterProvider router={router!} />;
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <Authenticator.Provider>
      <AuthenticatedApp />
      <Toaster />
    </Authenticator.Provider>
  </React.StrictMode>,
);
