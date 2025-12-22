/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import LanguageDetector from "i18next-browser-languagedetector";

import en from "@/locales/en.json";
import ptBR from "@/locales/pt_BR.json";

export const languages = [
  { code: "en", name: "English", nativeName: "English", flag: "🇺🇸" },
  { code: "pt_BR", name: "Portuguese (Brazil)", nativeName: "Português", flag: "🇧🇷" },
] as const;

export type LanguageCode = (typeof languages)[number]["code"];

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: {
      en: { translation: en },
      pt_BR: { translation: ptBR },
    },
    fallbackLng: "en",
    supportedLngs: languages.map((lang) => lang.code),
    detection: {
      order: ["localStorage", "navigator", "htmlTag"],
      lookupLocalStorage: "i18nextLng",
      caches: ["localStorage"],
    },
    interpolation: {
      escapeValue: false,
    },
  });

export default i18n;
