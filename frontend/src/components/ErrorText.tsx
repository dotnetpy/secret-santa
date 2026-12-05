import { useTranslation } from "react-i18next";

/** Shows a translated backend error code (see `errors.*` in the locale files). */
export default function ErrorText({ code, className = "" }: { code: string | null; className?: string }) {
  const { t } = useTranslation();
  if (!code) return null;
  return (
    <p role="alert" className={`rounded-lg bg-gift/20 px-3 py-2 text-sm ${className}`}>
      {t(`errors.${code}`, { defaultValue: t("errors.unknown") })}
    </p>
  );
}
