import { useState, useEffect } from 'react';
import { getHRUsers, createTask } from '../api.js';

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

export default function TaskForm({ onSuccess }) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [assignedTo, setAssignedTo] = useState('');
  const [hrUsers, setHrUsers] = useState([]);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    getHRUsers()
      .then((users) => {
        setHrUsers(users);
        if (users.length > 0) setAssignedTo(String(users[0].id));
      })
      .catch(() => setError('Failed to load HR users.'));
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    if (!title.trim()) {
      setError('Title is required.');
      return;
    }
    if (!assignedTo) {
      setError('Please select an HR agent to assign the task.');
      return;
    }
    setSubmitting(true);
    try {
      await createTask({
        title: title.trim(),
        description: description.trim() || undefined,
        assigned_to: Number(assignedTo),
      });
      setTitle('');
      setDescription('');
      setAssignedTo(hrUsers.length > 0 ? String(hrUsers[0].id) : '');
      onSuccess();
    } catch (err) {
      setError(err.message || 'Failed to create task.');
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
        <label style={LABEL_STYLE} htmlFor="task-title">Title *</label>
        <input
          id="task-title"
          type="text"
          required
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          style={INPUT_STYLE}
          placeholder="Task title"
        />
      </div>
      <div style={FIELD_STYLE}>
        <label style={LABEL_STYLE} htmlFor="task-desc">Description</label>
        <textarea
          id="task-desc"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          style={{ ...INPUT_STYLE, height: '80px', resize: 'vertical' }}
          placeholder="Optional description"
        />
      </div>
      <div style={FIELD_STYLE}>
        <label style={LABEL_STYLE} htmlFor="task-assign">Assign To *</label>
        <select
          id="task-assign"
          value={assignedTo}
          onChange={(e) => setAssignedTo(e.target.value)}
          style={INPUT_STYLE}
        >
          {hrUsers.length === 0 && <option value="">No HR agents available</option>}
          {hrUsers.map((user) => (
            <option key={user.id} value={String(user.id)}>
              {user.name}
            </option>
          ))}
        </select>
      </div>
      <button type="submit" style={BTN_STYLE} disabled={submitting}>
        {submitting ? 'Creating…' : 'Create Task'}
      </button>
    </form>
  );
}
