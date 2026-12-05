import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";

/** Mariah Carey – "All I Want for Christmas Is You" on Spotify (track id confirmed via Spotify oEmbed). */
const TRACK_URI = "spotify:track:0bYg9bo50gSsH3LtXe2SQn";
const IFRAME_API = "https://open.spotify.com/embed/iframe-api/v1";

/** The bits of Spotify's iFrame API we use (https://developer.spotify.com/documentation/embeds/references/iframe-api). */
interface EmbedController {
  play: () => void;
  destroy: () => void;
}
interface SpotifyIFrameAPI {
  createController: (
    element: HTMLElement,
    options: { uri: string; width?: string | number; height?: string | number },
    callback: (controller: EmbedController) => void,
  ) => void;
}
declare global {
  interface Window {
    onSpotifyIframeApiReady?: (api: SpotifyIFrameAPI) => void;
    __spotifyIframeApi?: SpotifyIFrameAPI;
  }
}

/** Load Spotify's iFrame API script once and resolve with it. */
function loadSpotifyApi(): Promise<SpotifyIFrameAPI> {
  if (window.__spotifyIframeApi) return Promise.resolve(window.__spotifyIframeApi);
  return new Promise((resolve) => {
    const previous = window.onSpotifyIframeApiReady;
    window.onSpotifyIframeApiReady = (api) => {
      window.__spotifyIframeApi = api;
      previous?.(api);
      resolve(api);
    };
    if (!document.querySelector(`script[src="${IFRAME_API}"]`)) {
      const script = document.createElement("script");
      script.src = IFRAME_API;
      script.async = true;
      document.body.appendChild(script);
    }
  });
}

/**
 * Spotify's compact player (no video), floating in the bottom-right corner. It tries to play as soon as the page opens; browsers
 * block sound until the visitor interacts with the page, so if that's refused it starts on the
 * first tap, click or key press anywhere (e.g. tapping the username field).
 * Visitors not logged in to Spotify hear a 30 s preview.
 */
export default function ChristmasMusic() {
  const { t } = useTranslation();
  const hostRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let controller: EmbedController | null = null;
    let cancelled = false;
    const events = ["pointerdown", "keydown", "touchstart"] as const;

    const playOnFirstInteraction = () => {
      controller?.play();
      events.forEach((e) => window.removeEventListener(e, playOnFirstInteraction, true));
    };

    loadSpotifyApi().then((api) => {
      const host = hostRef.current;
      if (cancelled || !host) return;
      // createController replaces this element with the player's iframe.
      const target = document.createElement("div");
      host.replaceChildren(target);
      api.createController(target, { uri: TRACK_URI, width: "100%", height: 80 }, (c) => {
        if (cancelled) return c.destroy();
        controller = c;
        c.play(); // Works only where the browser already allows sound.
        events.forEach((e) => window.addEventListener(e, playOnFirstInteraction, true));
      });
    });

    return () => {
      cancelled = true;
      events.forEach((e) => window.removeEventListener(e, playOnFirstInteraction, true));
      controller?.destroy();
    };
  }, []);

  return (
    <div
      ref={hostRef}
      aria-label={t("music.title")}
      className="fixed right-4 bottom-4 z-20 h-20 w-[min(20rem,calc(100vw-2rem))] overflow-hidden rounded-xl shadow-2xl"
    />
  );
}
