import { useTranslation } from "react-i18next";

/** Mariah Carey – "All I Want for Christmas Is You" on Spotify (track id confirmed via Spotify oEmbed). */
const TRACK_ID = "0bYg9bo50gSsH3LtXe2SQn";

/**
 * Spotify's compact embedded player: a slim bar with cover, title and a play button, no video.
 * We can't host the recording (copyright), and browsers block sound until the visitor taps,
 * so it plays from the player's own button. Visitors not logged in to Spotify hear a 30 s preview.
 */
export default function ChristmasMusic() {
  const { t } = useTranslation();

  return (
    <div className="mt-8">
      <p className="mb-2 text-center text-sm opacity-80">{t("music.label")}</p>
      <iframe
        className="block h-20 w-full rounded-xl"
        src={`https://open.spotify.com/embed/track/${TRACK_ID}?theme=0`}
        title={t("music.title")}
        allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture"
        loading="lazy"
      />
    </div>
  );
}
