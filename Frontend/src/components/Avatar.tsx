/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { MessageCircle, User } from "lucide-react";
import { useAuthenticator } from "@aws-amplify/ui-react";

type AvatarProps = {
  avatarType: "user" | "bot";
  size: null | "user" | "small";
};

export default function Avatar({ avatarType, size }: AvatarProps) {
  const { user } = useAuthenticator((context) => [context.user]);
  const username = user?.username;

  const sizeVariants = {
    default: "h-10 w-10 leading-10 text-lg",
    small: "h-8 w-8 leading-8 text-sm",
  };

  const sizeClasses =
    size !== null
      ? sizeVariants[size as keyof typeof sizeVariants]
      : sizeVariants.default;

  return (
    <div
      className={`${sizeClasses} flex flex-none select-none rounded-full
        ${
          avatarType && avatarType === "bot"
            ? "mr-2 bg-blue-600 dark:bg-blue-500"
            : "ml-2 bg-foreground text-background dark:bg-muted dark:text-foreground"
        }`}
    >
      {avatarType === "user" && (
        <span className="flex-1 text-center font-semibold">
          {username?.charAt(0).toUpperCase()}
        </span>
      )}

      {avatarType === "bot" && (
        <MessageCircle className="m-auto stroke-blue-200" />
      )}

      {!avatarType && (
        <User size={20} className="m-auto stroke-background" />
      )}
    </div>
  );
}
