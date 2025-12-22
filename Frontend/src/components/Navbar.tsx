/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { useAuthenticator } from "@aws-amplify/ui-react";
import { LogOut, Globe, ChevronDown } from "lucide-react";
import Avatar from "@/components/Avatar";
import { Link, useNavigate } from "react-router";
import { useTranslation } from "react-i18next";
import { languages } from "@/lib/i18n";
import {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuItem,
  DropdownMenuSub,
  DropdownMenuSubTrigger,
  DropdownMenuPortal,
  DropdownMenuSubContent,
} from "@/components/ui/dropdown-menu";

import AwsLogo from "@/assets/aws.svg";

export default function Navbar() {
  const { i18n } = useTranslation();
  const { signOut } = useAuthenticator((context) => [context.user]);
  const navigate = useNavigate();

  const handleSignOut = async () => {
    try {
      await signOut();
      navigate("/");
    } catch (error) {
      console.error(error);
    }
  };

  const env = import.meta.env;

  return (
    <nav className="sticky top-0 z-40 mb-1 flex w-full items-center justify-between border-b bg-background p-3 shadow-sm">
      <div />
      <Link to="/">
        <div className="flex items-center text-foreground hover:text-foreground/80">
          {env.VITE_APP_LOGO_URL ? (
            <img className="mr-2 h-6 w-6" src={env.VITE_APP_LOGO_URL} alt="Logo" />
          ) : (
            <img src={AwsLogo} alt="AWS" className="mr-2 h-6 w-6" />
          )}
          <h1 className="text-md font-bold leading-8">{env.VITE_APP_NAME}</h1>
        </div>
      </Link>

      <div className="flex items-center gap-2">
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <div className="flex cursor-pointer items-center">
              <Avatar size="small" avatarType="user" />
              <ChevronDown className="ml-1 h-4 w-4 text-muted-foreground" />
            </div>
          </DropdownMenuTrigger>
          <DropdownMenuContent className="w-56" align="end">
            <DropdownMenuLabel>Menu</DropdownMenuLabel>
            <DropdownMenuSeparator />

            <DropdownMenuSub>
              <DropdownMenuSubTrigger className="cursor-pointer">
                <Globe className="mr-2 h-4 w-4" />
                <span>Language</span>
              </DropdownMenuSubTrigger>
              <DropdownMenuPortal>
                <DropdownMenuSubContent className="w-48">
                  {languages.map((lang) => (
                    <DropdownMenuItem
                      key={lang.code}
                      className={
                        lang.code === i18n.language
                          ? "bg-primary text-primary-foreground"
                          : undefined
                      }
                      onClick={() => i18n.changeLanguage(lang.code)}
                    >
                      <span className="mr-2">{lang.flag}</span>
                      <span className="text-sm">{lang.nativeName}</span>
                    </DropdownMenuItem>
                  ))}
                </DropdownMenuSubContent>
              </DropdownMenuPortal>
            </DropdownMenuSub>
            <DropdownMenuSeparator />
            <DropdownMenuItem className="cursor-pointer" onClick={handleSignOut}>
              <LogOut className="mr-2 h-4 w-4" />
              <span>Logout</span>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </nav>
  );
}
