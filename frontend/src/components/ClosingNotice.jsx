import React, { useEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';
import { SITE_CLOSING, CLOSING_DATE } from '../utils/siteClosing';

/**
 * Site-closing bar, shown on every page while VITE_SITE_CLOSING is on.
 *
 * Sits above the cookie bar and publishes its own height, as CookieConsent does,
 * so the cold-start toast stacks above both. Dismissal lasts until the next page
 * load on purpose: nothing is stored, and the notice should keep coming back.
 */
const ClosingNotice = ({ onTabChange }) => {
    const [open, setOpen] = useState(SITE_CLOSING);
    const barRef = useRef(null);

    useEffect(() => {
        const el = barRef.current;
        if (!el) return undefined;
        const root = document.documentElement;
        const publish = () => root.style.setProperty('--closing-bar-height', `${el.offsetHeight}px`);
        publish();
        const observer = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(publish);
        observer?.observe(el);
        return () => {
            observer?.disconnect();
            root.style.setProperty('--closing-bar-height', '0px');
        };
    }, [open]);

    if (!open) return null;

    return (
        <div
            ref={barRef}
            role="region"
            aria-label="Site closing notice"
            className="fixed left-0 right-0 px-4 py-2.5 flex items-center gap-3"
            style={{
                bottom: 'var(--cookie-bar-height, 0px)',
                zIndex: 59,
                background: 'var(--bg-surface)',
                borderTop: '1px solid var(--gold-primary)',
                fontFamily: "'Outfit', sans-serif",
            }}
        >
            <p className="text-xs sm:text-[13px] leading-relaxed flex-1 sm:text-center" style={{ color: 'var(--text-secondary)' }}>
                <strong style={{ color: 'var(--gold-primary)' }}>DongAnh Capital closes on {CLOSING_DATE}.</strong>{' '}
                Until then you can download or delete your data from{' '}
                <button
                    onClick={() => onTabChange('profile')}
                    className="underline underline-offset-2 cursor-pointer"
                    style={{ background: 'none', border: 'none', color: 'var(--gold-primary)', font: 'inherit', padding: 0 }}
                >
                    your profile
                </button>.
            </p>
            <button
                onClick={() => setOpen(false)}
                className="shrink-0 p-1.5 cursor-pointer"
                style={{ background: 'none', border: 'none', color: 'var(--text-muted)' }}
                aria-label="Dismiss closing notice"
            >
                <X size={14} />
            </button>
        </div>
    );
};

export default ClosingNotice;
