/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { Outlet } from "react-router";
import NavBar from "@/components/Navbar";
import HeaderGradient from "@/components/HeaderGradient";

export default function Root() {
  return (
    <>
      <NavBar />
      <main className="container mx-auto mt-4">
        <HeaderGradient />
        <Outlet />
      </main>
    </>
  );
}
