const OVERLAY_STYLE = {
  position: 'fixed',
  inset: 0,
  backgroundColor: 'rgba(0, 0, 0, 0.55)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 1000,
};

const DIALOG_STYLE = {
  backgroundColor: '#fff',
  borderRadius: '12px',
  padding: '32px 36px',
  minWidth: '320px',
  maxWidth: '440px',
  width: '90%',
  boxShadow: '0 20px 60px rgba(0,0,0,0.25)',
  position: 'relative',
  textAlign: 'center',
};

const CLOSE_BTN_STYLE = {
  position: 'absolute',
  top: '12px',
  right: '16px',
  background: 'none',
  border: 'none',
  fontSize: '1.4em',
  cursor: 'pointer',
  color: '#6b7280',
  lineHeight: 1,
  padding: '2px 6px',
};

const HEADING_STYLE = {
  fontSize: '1.15em',
  fontWeight: 600,
  color: '#1f2937',
  marginBottom: '10px',
};

const SUBTEXT_STYLE = {
  color: '#6b7280',
  fontSize: '0.95em',
};

export default function StartCallModal({ interview, onClose }) {
  if (!interview) return null;

  const mode = interview.mode
    ? interview.mode.charAt(0).toUpperCase() + interview.mode.slice(1)
    : 'Unknown';

  return (
    <div style={OVERLAY_STYLE} onClick={onClose}>
      <div style={DIALOG_STYLE} onClick={(e) => e.stopPropagation()}>
        <button style={CLOSE_BTN_STYLE} onClick={onClose} aria-label="Close">
          ×
        </button>
        <p style={HEADING_STYLE}>
          🎤 Starting {mode} call with {interview.candidate_name}
        </p>
        <p style={SUBTEXT_STYLE}>Voice/Video/Chat room functionality is coming soon!</p>
      </div>
    </div>
  );
}
