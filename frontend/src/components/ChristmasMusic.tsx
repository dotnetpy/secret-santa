import { useState } from "react";
import { useTranslation } from "react-i18next";

/** Mariah Carey – "All I Want For Christmas Is You" (Official Video), MariahCareyVEVO. */
const VIDEO_ID = "yXQViqx6GMY";

/**
 * Plays the song through YouTube's official embedded player. We can't host the recording
 * ourselves (copyright), and browsers block sound until the visitor taps, so it starts
 * on a button press. youtube-nocookie.com keeps YouTube from setting cookies until play.
 */
export default function ChristmasMusic() {
  const { t } = useTranslation();
  const [playing, setPlaying] = useState(false);

  return (
    <div className="mt-8">
      <button
        type="button"
        className="btn-ghost w-full"
        aria-pressed={playing}
        onClick={() => setPlaying((p) => !p)}
      >
        {playing ? t("music.stop") : t("music.play")}
      </button>
      {playing && (
        <div className="mt-3 aspect-video w-full overflow-hidden rounded-xl ring-1 ring-gold/40">
          <iframe
            className="size-full"
            src={`https://www.youtube-nocookie.com/embed/${VIDEO_ID}?autoplay=1&rel=0&playsinline=1`}
            title={t("music.title")}
            allow="autoplay; encrypted-media; picture-in-picture"
            referrerPolicy="strict-origin-when-cross-origin"
            allowFullScreen
          />
        </div>
      )}
    </div>
  );
}
