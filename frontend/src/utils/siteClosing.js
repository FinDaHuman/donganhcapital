// Build-time switch for the closing notice. Off unless VITE_SITE_CLOSING=true.
// Set SITE_CLOSING=true on the backend at the same time: that is what actually
// blocks new accounts, this only explains it.
export const SITE_CLOSING = import.meta.env.VITE_SITE_CLOSING === 'true';
export const CLOSING_DATE = '31 May 2027';
