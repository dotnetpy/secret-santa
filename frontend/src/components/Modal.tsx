import { useEffect, useRef, type ReactNode } from "react";

/** A centered dialog on top of a dimmed page. Closes on Escape and on a click outside. */
export default function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);

  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
      className="m-auto w-[min(28rem,calc(100vw-2rem))] rounded-2xl bg-pine-dark p-0 text-cream shadow-2xl ring-1 ring-gold/30 backdrop:bg-black/60"
    >
      <div className="p-6">
        <h2 className="mb-4 text-xl font-bold text-gold">{title}</h2>
        {children}
      </div>
    </dialog>
  );
}
