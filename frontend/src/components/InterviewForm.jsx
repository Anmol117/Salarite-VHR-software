import { useState } from 'react';
import { createInterview } from '../api.js';

const INPUT_STYLE = {
  width: '100%',
  padding: '8px 10px',
  borderRadius: '6px',
  border: '1px solid #d1d5db',
  fontSize: '0.95em',
  boxSizing: 'border-box',
};

const LABEL_STYLE = {
  display: 'block',
  marginBottom: '4px',
  fontWeight: 500,
  color: '#374151',
  fontSize: '0.9em',
};

const FIELD_STYLE = {
  marginBottom: '14px',
};

const BTN_STYLE = {
  padding: '9px 20px',
  backgroundColor: '#3b82f6',
  color: '#fff',
  border: 'none',
  borderRadius: '6px',
  cursor: 'pointer',
  fontWeight: 600,
  fontSize: '0.95em',
};

export default function InterviewForm({ tasks, onSuccess }) {
  const [candidateName, setCandidateName] = useState('');
  const [candidateEmail, setCandidateEmail] = useState('');
  const [taskId, setTaskId] = useState('');
  const [mode, setMode] = useState('voice');
  const [scheduledAt, setScheduledAt] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    if (!candidateName.trim()) {
      setError('Candidate name is required.');
      return;
    }
    if (!candidateEmail.trim()) {
      setError('Candidate email is required.');
      return;
    }
    if (!scheduledAt) {
      setError('Scheduled date/time is required.');
      return;
    }
    setSubmitting(true);
    try {
      await createInterview({
        candidate_name: candidateName.trim(),
        candidate_email: candidateEmail.trim(),
        task_id: taskId ? Number(taskId) : undefined,
        mode,
        scheduled_at: new Date(scheduledAt).toISOString(),
      });
      setCandidateName('');
      setCandidateEmail('');
      setTaskId('');
      setMode('voice');
      setScheduledAt('');
      onSuccess();
    } catch (err) {
      setError(err.message || 'Failed to schedule interview.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} style={{ maxWidth: '480px' }}>
      {error && (
        <p style={{ color: '#dc2626', marginBottom: '12px', fontSize: '0.9em' }}>{error}</p>
      )}
      <div style={FIELD_STYLE}>
        <label style={LABEL_STYLE} htmlFor="iv-name">Candidate Name *</label>
        <input
          id="iv-name"
          type="text"
          required
          value={candidateName}
          onChange={(e) => setCandidateName(e.target.value)}
          style={INPUT_STYLE}
          placeholder="Full name"
        />
      </div>
      <div style={FIELD_STYLE}>
        <label style={LABEL_STYLE} htmlFor="iv-email">Candidate Email *</label>
        <input
          id="iv-email"
          type="email"
          required
          value={candidateEmail}
          onChange={(e) => setCandidateEmail(e.target.value)}
          style={INPUT_STYLE}
          placeholder="email@example.com"
        />
      </div>
      <div style={FIELD_STYLE}>
        <label style={LABEL_STYLE} htmlFor="iv-task">Task (optional)</label>
        <select
          id="iv-task"
          value={taskId}
          onChange={(e) => setTaskId(e.target.value)}
          style={INPUT_STYLE}
        >
          <option value="">None</option>
          {(tasks || []).map((task) => (
            <option key={task.id} value={String(task.id)}>
              {task.title}
            </option>
          ))}
        </select>
      </div>
      <div style={FIELD_STYLE}>
        <label style={LABEL_STYLE} htmlFor="iv-mode">Mode *</label>
        <select
          id="iv-mode"
          value={mode}
          onChange={(e) => setMode(e.target.value)}
          style={INPUT_STYLE}
        >
          <option value="voice">Voice</option>
          <option value="video">Video</option>
          <option value="chat">Chat</option>
        </select>
      </div>
      <div style={FIELD_STYLE}>
        <label style={LABEL_STYLE} htmlFor="iv-scheduled">Scheduled At *</label>
        <input
          id="iv-scheduled"
          type="datetime-local"
          required
          value={scheduledAt}
          onChange={(e) => setScheduledAt(e.target.value)}
          style={INPUT_STYLE}
        />
      </div>
      <button type="submit" style={BTN_STYLE} disabled={submitting}>
        {submitting ? 'Scheduling…' : 'Schedule Interview'}
      </button>
    </form>
  );
}
