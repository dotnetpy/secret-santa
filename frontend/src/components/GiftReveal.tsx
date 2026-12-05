import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, ApiError } from "../api.ts";
import ErrorText from "./ErrorText.tsx";

const REVEAL_SECONDS = 30;

type State = { kind: "closed" } | { kind: "loading" } | { kind: "open"; url: string };

/**
 * A wrapped gift. Tap it: the match image is fetched, the lid pops off and the image
 * shows for 30 seconds with a countdown ring, then everything goes back in the box
 * and the image's object URL is revoked. Tap again to look again.
 */
export default function GiftReveal({ drawId, seen, onSeen }: { drawId: string; seen: boolean; onSeen: () => void }) {
  const { t, i18n } = useTranslation();
  const reduceMotion = useReducedMotion() ?? false;
  const [state, setState] = useState<State>({ kind: "closed" });
  const [error, setError] = useState<string | null>(null);
  const urlRef = useRef<string | null>(null);

  const close = () => {
    if (urlRef.current) URL.revokeObjectURL(urlRef.current);
    urlRef.current = null;
    setState({ kind: "closed" });
  };

  // Revoke the image if the card goes away while it's open.
  useEffect(() => () => {
    if (urlRef.current) URL.revokeObjectURL(urlRef.current);
  }, []);

  async function open() {
    setError(null);
    setState({ kind: "loading" });
    try {
      const url = await api.matchImage(drawId, i18n.language);
      urlRef.current = url;
      setState({ kind: "open", url });
      onSeen();
    } catch (e) {
      setError(e instanceof ApiError ? e.code : "unknown");
      setState({ kind: "closed" });
    }
  }

  return (
    <div className="flex flex-col items-center">
      <AnimatePresence mode="wait" initial={false}>
        {state.kind === "open" ? (
          <motion.div
            key="match"
            className="w-full"
            initial={reduceMotion ? { opacity: 0 } : { opacity: 0, scale: 0.6, y: 40 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={reduceMotion ? { opacity: 0 } : { opacity: 0, scale: 0.6, y: 40 }}
            transition={{ type: "spring", stiffness: 180, damping: 18 }}
          >
            <img
              src={state.url}
              alt={t("my.matchImageAlt")}
              className="w-full rounded-xl shadow-2xl ring-2 ring-gold/60"
              draggable={false}
              onContextMenu={(e) => e.preventDefault()}
            />
            <div className="mt-4 flex items-center justify-center gap-4">
              <Countdown seconds={REVEAL_SECONDS} onDone={close} reduceMotion={reduceMotion} />
              <button type="button" className="btn-ghost" onClick={close}>
                {t("my.closeGift")}
              </button>
            </div>
          </motion.div>
        ) : (
          <motion.button
            key="gift"
            type="button"
            onClick={open}
            disabled={state.kind === "loading"}
            className="group flex flex-col items-center gap-4 rounded-2xl p-4 focus-visible:ring-2 focus-visible:ring-gold focus-visible:outline-none"
            exit={reduceMotion ? { opacity: 0 } : { opacity: 0, scale: 1.15 }}
            transition={{ duration: 0.25 }}
          >
            <GiftBox opening={state.kind === "loading"} reduceMotion={reduceMotion} />
            <span className="btn-primary text-lg">
              {state.kind === "loading" ? t("my.opening") : seen ? t("my.lookAgain") : t("my.unwrap")}
            </span>
          </motion.button>
        )}
      </AnimatePresence>
      <ErrorText code={error} className="mt-3" />
    </div>
  );
}

/** A red box with a gold ribbon and bow. While opening, the lid pops up and tilts. */
function GiftBox({ opening, reduceMotion }: { opening: boolean; reduceMotion: boolean }) {
  return (
    <motion.div
      className="relative h-36 w-40"
      animate={opening || reduceMotion ? { rotate: 0 } : { rotate: [0, -3, 3, -2, 0] }}
      transition={opening ? { duration: 0.2 } : { duration: 1.2, repeat: Infinity, repeatDelay: 2.5 }}
      aria-hidden
    >
      {/* Box */}
      <div className="absolute bottom-0 left-2 h-24 w-36 rounded-b-md bg-gift shadow-lg">
        <div className="absolute inset-y-0 left-1/2 w-5 -translate-x-1/2 bg-gold" />
      </div>
      {/* Lid with bow */}
      <motion.div
        className="absolute top-6 left-0 h-9 w-40 rounded-md bg-gift shadow-md brightness-110"
        animate={opening && !reduceMotion ? { y: -50, rotate: -18, x: -10 } : { y: 0, rotate: 0, x: 0 }}
        transition={{ type: "spring", stiffness: 260, damping: 14 }}
      >
        <div className="absolute inset-y-0 left-1/2 w-5 -translate-x-1/2 bg-gold" />
        <div className="absolute -top-6 left-1/2 flex -translate-x-1/2 gap-1">
          <span className="block h-7 w-9 -rotate-12 rounded-full border-[6px] border-gold" />
          <span className="block h-7 w-9 rotate-12 rounded-full border-[6px] border-gold" />
        </div>
      </motion.div>
    </motion.div>
  );
}

/** A gold ring that empties over `seconds`, with a star running around it and the seconds left inside. */
function Countdown({ seconds, onDone, reduceMotion }: { seconds: number; onDone: () => void; reduceMotion: boolean }) {
  const { t } = useTranslation();
  const [left, setLeft] = useState(seconds);
  const onDoneRef = useRef(onDone);
  onDoneRef.current = onDone;

  useEffect(() => {
    const end = Date.now() + seconds * 1000;
    const id = window.setInterval(() => {
      const remaining = Math.max(0, Math.ceil((end - Date.now()) / 1000));
      setLeft(remaining);
      if (remaining === 0) {
        window.clearInterval(id);
        onDoneRef.current();
      }
    }, 250);
    return () => window.clearInterval(id);
  }, [seconds]);

  const r = 26;
  const circumference = 2 * Math.PI * r;
  const fraction = left / seconds;
  // The ring starts at 12 o'clock and runs clockwise; the star sits where the gold arc ends.
  const theta = 2 * Math.PI * fraction;

  return (
    <div className="relative size-16" role="timer" aria-label={t("my.secondsLeft", { count: left })}>
      <svg viewBox="0 0 64 64" className="size-16 -rotate-90">
        <circle cx="32" cy="32" r={r} fill="none" stroke="currentColor" strokeOpacity="0.15" strokeWidth="5" />
        <circle
          cx="32"
          cy="32"
          r={r}
          fill="none"
          className="stroke-gold"
          strokeWidth="5"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - fraction)}
          style={{ transition: reduceMotion ? "none" : "stroke-dashoffset 0.25s linear" }}
        />
      </svg>
      {!reduceMotion && (
        <span
          className="absolute text-sm text-gold"
          style={{ left: `${32 + r * Math.sin(theta) - 7}px`, top: `${32 - r * Math.cos(theta) - 10}px` }}
          aria-hidden
        >
          ★
        </span>
      )}
      <span className="absolute inset-0 grid place-items-center text-sm font-semibold tabular-nums">{left}</span>
    </div>
  );
}
