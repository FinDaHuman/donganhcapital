import React from 'react';
import { AlertTriangle } from 'lucide-react';

// Days whose stored scores are wrong because the pipeline ran at the wrong time.
// The rows are left as published; this says what is wrong with them.
const BEFORE_CLOSE = 'These scores were computed before the market closed, from incomplete prices. Do not rely on them.';

const NOTES = {
    ai: {
        '2026-12-02': BEFORE_CLOSE,
        '2026-12-11': 'These scores were computed before the 11 December session opened. They describe the 10 December session.',
    },
    ltr: {
        '2026-12-02': BEFORE_CLOSE,
        '2026-12-16': `${BEFORE_CLOSE} No scores exist for 15 December.`,
    },
    bcd: {
        '2026-12-02': BEFORE_CLOSE,
    },
};

const SignalDateNote = ({ model, date }) => {
    const note = NOTES[model][date];
    if (!note) return null;
    return (
        <div
            role="note"
            className="flex items-start gap-3 p-3 rounded-xl mb-5 text-xs leading-relaxed"
            style={{ background: 'var(--bg-surface)', border: '1px solid var(--market-down)', color: 'var(--text-secondary)' }}
        >
            <AlertTriangle size={14} className="mt-px shrink-0" style={{ color: 'var(--market-down)' }} />
            <span><strong style={{ color: 'var(--market-down)' }}>Data issue.</strong> {note}</span>
        </div>
    );
};

export default SignalDateNote;
