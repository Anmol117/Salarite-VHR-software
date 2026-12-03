import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getTasks, getInterviews, updateTask } from '../api.js';
import InterviewForm from '../components/InterviewForm.jsx';
import StartCallModal from '../components/StartCallModal.jsx';

// ─── Shared style constants ───────────────────────────────────────────────────

const PAGE_STYLE = {
  minHeight: '100vh',
  backgroundColor: '#f9fafb',
  fontFamily: "'Inter', system-ui, sans-serif",
};

const HEADER_STYLE = {
  backgroundColor: '#fff',
  borderBottom: '1px solid #e5e7eb',
  padding: '14px 32px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
};

const LOGO_STYLE = {
  fontWeight: 700,
  fontSize: '1.2em',
  color: '#1f2937',
  letterSpacing: '-0.3px',
};

const WELCOME_STYLE = {
  color: '#6b7280',
  fontSize: '0.9em',
};

const SIGNOUT_BTN_STYLE = {
  padding: '7px 16px',
  backgroundColor: '#f3f4f6',
  color: '#374151',
  border: '1px solid #d1d5db',
  borderRadius: '6px',
  cursor: 'pointer',
  fontWeight: 500,
  fontSize: '0.9em',
};

const CONTENT_STYLE = {
  maxWidth: '1100px',
  margin: '0 auto',
  padding: '32px 24px',
};

const SECTION_STYLE = {
  backgroundColor: '#fff',
  borderRadius: '10px',
  border: '1px solid #e5e7eb',
  padding: '24px 28px',
  marginBottom: '28px',
};

const SECTION_TITLE_STYLE = {
  fontSize: '1.05em',
  fontWeight: 600,
  color: '#111827',
  marginTop: 0,
  marginBottom: '18px',
};

const TABLE_STYLE = {
  width: '100%',
  borderCollapse: 'collapse',
  fontSize: '0.95em',
};

const TH_STYLE = {
  textAlign: 'left',
  padding: '10px 12px',
  borderBottom: '2px solid #e5e7eb',
  color: '#374151',
  fontWeight: 600,
  whiteSpace: 'nowrap',
};

const TD_STYLE = {
  padding: '10px 12px',
  borderBottom: '1px solid #f3f4f6',
  color: '#1f2937',
  verticalAlign: 'middle',
};

const INPUT_STYLE = {
  padding: '6px 8px',
  borderRadius: '5px',
  border: '1px solid #d1d5db',
  fontSize: '0.9em',
  width: '100%',
  boxSizing: 'border-box',
};

const SELECT_STYLE = {
  padding: '6px 8px',
  borderRadius: '5px',
  border: '1px solid #d1d5db',
  fontSize: '0.9em',
  backgroundColor: '#fff',
};

const BTN_STYLE = {
  padding: '6px 14px',
  backgroundColor: '#3b82f6',
  color: '#fff',
  border: 'none',
  borderRadius: '5px',
  cursor: 'pointer',
  fontWeight: 600,
  fontSize: '0.88em',
  whiteSpace: 'nowrap',
};

const CALL_BTN_STYLE = {
  padding: '6px 14px',
  backgroundColor: '#10b981',
  color: '#fff',
  border: 'none',
  borderRadius: '5px',
  cursor: 'pointer',
  fontWeight: 600,
  fontSize: '0.88em',
  whiteSpace: 'nowrap',
};

const ERROR_STYLE = {
  color: '#dc2626',
  fontSize: '0.82em',
  marginTop: '4px',
};

const EMPTY_STYLE = {
  color: '#6b7280',
  fontStyle: 'italic',
  fontSize: '0.95em',
};

// ─── TaskRow ─────────────────────────────────────────────────────────────────

function TaskRow({ task, onUpdated }) {
  const [status, setStatus] = useState(task.status);
  const [progressNote, setProgressNote] = useState(task.progress_note || '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  async function handleUpdate() {
    setError('');
    setSaving(true);
    try {
      await updateTask(task.id, { status, progress_note: progressNote });
      onUpdated();
    } catch (err) {
      setError(err.message || 'Update failed.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <tr>
      <td style={TD_STYLE}>{task.title}</td>
      <td style={TD_STYLE}>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          style={SELECT_STYLE}
        >
          <option value="pending">pending</option>
          <option value="in_progress">in_progress</option>
          <option value="completed">completed</option>
        </select>
      </td>
      <td style={{ ...TD_STYLE, minWidth: '200px' }}>
        <input
          type="text"
          value={progressNote}
          onChange={(e) => setProgressNote(e.target.value)}
          placeholder="Add a note…"
          style={INPUT_STYLE}
        />
      </td>
      <td style={TD_STYLE}>
        <button onClick={handleUpdate} disabled={saving} style={BTN_STYLE}>
          {saving ? 'Saving…' : 'Update'}
        </button>
        {error && <p style={ERROR_STYLE}>{error}</p>}
      </td>
    </tr>
  );
}

// ─── HRDashboard ─────────────────────────────────────────────────────────────

export default function HRDashboard() {
  const navigate = useNavigate();

  const user = (() => {
    try {
      return JSON.parse(localStorage.getItem('user'));
    } catch {
      return null;
    }
  })();

  const [tasks, setTasks] = useState([]);
  const [interviews, setInterviews] = useState([]);
  const [activeInterview, setActiveInterview] = useState(null);

  function signOut() {
    localStorage.removeItem('user');
    navigate('/');
  }

  async function fetchData() {
    try {
      const [t, iv] = await Promise.all([getTasks(), getInterviews()]);
      setTasks(t);
      setInterviews(iv);
    } catch (err) {
      if (err.status === 401) {
        localStorage.removeItem('user');
        navigate('/');
        return;
      }
      // Polling errors are swallowed silently — last data remains visible
    }
  }

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 4000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div style={PAGE_STYLE}>
      {/* Modal rendered at top level, controlled by activeInterview */}
      <StartCallModal
        interview={activeInterview}
        onClose={() => setActiveInterview(null)}
      />

      {/* Header */}
      <header style={HEADER_STYLE}>
        <div>
          <span style={LOGO_STYLE}>Salarite</span>
          {user?.name && (
            <span style={{ ...WELCOME_STYLE, marginLeft: '16px' }}>
              Welcome, {user.name}
            </span>
          )}
        </div>
        <button onClick={signOut} style={SIGNOUT_BTN_STYLE}>
          Sign Out
        </button>
      </header>

      <main style={CONTENT_STYLE}>

        {/* My Tasks */}
        <section style={SECTION_STYLE}>
          <h2 style={SECTION_TITLE_STYLE}>My Tasks</h2>
          {tasks.length === 0 ? (
            <p style={EMPTY_STYLE}>No tasks assigned to you yet.</p>
          ) : (
            <table style={TABLE_STYLE}>
              <thead>
                <tr>
                  <th style={TH_STYLE}>Title</th>
                  <th style={TH_STYLE}>Status</th>
                  <th style={TH_STYLE}>Progress Note</th>
                  <th style={TH_STYLE}>Action</th>
                </tr>
              </thead>
              <tbody>
                {tasks.map((task) => (
                  <TaskRow key={task.id} task={task} onUpdated={fetchData} />
                ))}
              </tbody>
            </table>
          )}
        </section>

        {/* Schedule Interview */}
        <section style={SECTION_STYLE}>
          <h2 style={SECTION_TITLE_STYLE}>Schedule Interview</h2>
          <InterviewForm
            tasks={tasks}
            onSuccess={fetchData}
          />
        </section>

        {/* Interviews */}
        <section style={SECTION_STYLE}>
          <h2 style={SECTION_TITLE_STYLE}>Interviews</h2>
          {interviews.length === 0 ? (
            <p style={EMPTY_STYLE}>No interviews scheduled yet.</p>
          ) : (
            <table style={TABLE_STYLE}>
              <thead>
                <tr>
                  <th style={TH_STYLE}>Candidate Name</th>
                  <th style={TH_STYLE}>Candidate Email</th>
                  <th style={TH_STYLE}>Mode</th>
                  <th style={TH_STYLE}>Scheduled At</th>
                  <th style={TH_STYLE}>Status</th>
                  <th style={TH_STYLE}>Action</th>
                </tr>
              </thead>
              <tbody>
                {interviews.map((iv) => (
                  <tr key={iv.id}>
                    <td style={TD_STYLE}>{iv.candidate_name}</td>
                    <td style={TD_STYLE}>{iv.candidate_email}</td>
                    <td style={TD_STYLE}>{iv.mode}</td>
                    <td style={TD_STYLE}>
                      {iv.scheduled_at
                        ? new Date(iv.scheduled_at).toLocaleString()
                        : '—'}
                    </td>
                    <td style={TD_STYLE}>{iv.status}</td>
                    <td style={TD_STYLE}>
                      <button
                        style={CALL_BTN_STYLE}
                        onClick={() => setActiveInterview(iv)}
                      >
                        Start Call
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

      </main>
    </div>
  );
}
