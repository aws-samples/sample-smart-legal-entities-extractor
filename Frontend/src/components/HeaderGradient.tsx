/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { useEffect, useRef } from "react";
import { cn } from "@/lib/utils";

interface HeaderGradientProps {
  lightColors?: string[];
  darkColors?: string[];
  lightOpacity?: number;
  darkOpacity?: number;
  animationDuration?: number;
  animate?: boolean;
  angle?: string;
  className?: string;
}

export default function HeaderGradient({
  lightColors = ["#feb303", "#8e07ef", "#feb303"],
  darkColors = ["#36b49f", "#DBFF75", "#36b49f"],
  lightOpacity = 40,
  darkOpacity = 100,
  animationDuration = 12,
  animate = false,
  angle = "90deg",
  className,
}: HeaderGradientProps) {
  const styleRef = useRef<HTMLStyleElement>(null);

  const createGradientString = (colors: string[], gradientAngle: string) => {
    const loopable = colors[0] !== colors[colors.length - 1] ? [...colors, colors[0]] : colors;
    return `linear-gradient(${gradientAngle}, ${loopable.join(", ")})`;
  };

  const getScale = (colors: string[]) => Math.max(colors.length * 80, 200);
  const lightScale = getScale(lightColors);
  const darkScale = getScale(darkColors);

  useEffect(() => {
    if (!styleRef.current || !animate) {
      if (styleRef.current) styleRef.current.textContent = "";
      return;
    }

    styleRef.current.textContent = `
      @keyframes slideGradient {
        0% { background-position: 0% 50%; }
        100% { background-position: ${lightScale}% 50%; }
      }
      .gradient-animate {
        background: ${createGradientString(lightColors, angle)};
        background-size: ${lightScale}% ${lightScale}%;
        animation: slideGradient ${animationDuration}s ease infinite;
      }
      @keyframes slideDarkGradient {
        0% { background-position: 0% 50%; }
        100% { background-position: ${darkScale}% 50%; }
      }
      .dark .gradient-animate {
        background: ${createGradientString(darkColors, angle)} !important;
        background-size: ${darkScale}% ${darkScale}% !important;
        animation: slideDarkGradient ${animationDuration}s ease infinite !important;
      }
    `;
  }, [lightColors, darkColors, animationDuration, animate, angle, lightScale, darkScale]);

  return (
    <div className={cn("absolute inset-0 -z-10 mx-0 max-w-none overflow-hidden", className)}>
      <div className="absolute left-1/2 top-0 ml-[-38rem] h-[25rem] w-[81.25rem] dark:[mask-image:linear-gradient(white,transparent)]">
        <div
          className={cn(
            "absolute inset-0 [mask-image:radial-gradient(farthest-side_at_top,white,transparent)]",
            animate && "gradient-animate"
          )}
          style={animate ? undefined : {
            background: createGradientString(lightColors, angle),
            backgroundSize: `${lightScale}% ${lightScale}%`,
            opacity: lightOpacity / 100,
          }}
        />
        <svg
          viewBox="0 0 1113 440"
          aria-hidden="true"
          className="absolute left-1/2 top-0 ml-[-19rem] w-[69.5625rem] fill-white blur-[30px] dark:hidden"
        >
          <path d="M.016 439.5s-9.5-300 434-300S882.516 20 882.516 20V0h230.004v439.5H.016Z" />
        </svg>
        <style ref={styleRef} />
        <style>{`
          .dark .gradient-static {
            background: ${createGradientString(darkColors, angle)} !important;
            background-size: ${darkScale}% ${darkScale}% !important;
            opacity: ${darkOpacity / 100} !important;
          }
        `}</style>
      </div>
    </div>
  );
}
