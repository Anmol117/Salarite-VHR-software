import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getTasks, getInterviews } from '../api.js';
import TaskForm from '../components/TaskForm.jsx';
import TaskList from '../components/TaskList.jsx';

const PAGE_STYLE = {
  minHeight: '100vh',
  backgroundColor: '#f9fafb',
  fontFamily: "'Segoe UI', system-ui, sans-serif",
};

const HEADER_STYLE = {
  backgroundColor: '#fff',
  borderBottom: '1px solid #e5e7eb',
  padding: '0 32px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  height: '60px',
};

const HEADER_TITLE_STYLE = {
  fontSize: '1.2em',
  fontWeight: 700,
  color: '#1f2937',
  margin: 0,
};

const HEADER_RIGHT_STYLE = {
  display: 'flex',
  alignItems: 'center',
  gap: '16px',
};

const USERNAME_STYLE = {
  color: '#6b7280',
  fontSize: '0.95em',
};

const SIGNOUT_BTN_STYLE = {
  padding: '7px 16px',
  backgroundColor: '#ef4444',
  color: '#fff',
  border: 'none',
  borderRadius: '6px',
  cursor: 'pointer',
  fontWeight: 600,
  fontSize: '0.9em',
};

const CONTENT_STYLE = {
  maxWidth: '960px',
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
  fontWeight: 700,
  color: '#111827',
  marginTop: 0,
  marginBottom: '20px',
  paddingBottom: '12px',
  borderBottom: '1px solid #f3f4f6',
};

const ERROR_STYLE = {
  backgroundColor: '#fef2f2',
  border: '1px solid #fecaca',
  borderRadius: '6px',
  color: '#dc2626',
  padding: '10px 14px',
  marginBottom: '16px',
  fontSize: '0.9em',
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
};

const TD_STYLE = {
  padding: '10px 12px',
  borderBottom: '1px solid #f3f4f6',
  color: '#1f2937',
  verticalAlign: 'top',
};

const STATUS_BADGE_STYLE = {
  scheduled: { backgroundColor: '#3b82f6', color: '#fff', padding: '2px 10px', borderRadius: '12px', display: 'inline-block', fontSize: '0.85em' },
  completed: { backgroundColor: '#22c55e', color: '#fff', padding: '2px 10px', borderRadius: '12px', display: 'inline-block', fontSize: '0.85em' },
  cancelled: { backgroundColor: '#9ca3af', color: '#fff', padding: '2px 10px', borderRadius: '12px', display: 'inline-block', fontSize: '0.85em' },
};

export default function EmployerDashboard() {
  const navigate = useNavigate();
  const [tasks, setTasks] = useState([]);
  const [interviews, setInterviews] = useState([]);
  const [tasksError, setTasksError] = useState('');
  const [interviewsError, setInterviewsError] = useState('');

  const user = (() => {
    try {
      return JSON.parse(localStorage.getItem('user'));
    } catch {
      return null;
    }
  })();

  function handleSignOut() {
    localStorage.clear();
    navigate('/');
  }

  async function fetchTasks() {
    try {
      const fetchedTasks = await getTasks();
      setTasks(fetchedTasks);
      setTasksError('');
    } catch (err) {
      if (err.status === 401) {
        localStorage.clear();
        navigate('/');
        return;
      }
      // Only show error on the initial fetch; polling errors are swallowed silently
      // so the last-fetched data remains visible without UI disruption.
      setTasksError(err.message || 'Failed to load tasks.');
    }
  }

  async function fetchInterviews() {
    try {
      const fetchedInterviews = await getInterviews();
      setInterviews(fetchedInterviews);
      setInterviewsError('');
    } catch (err) {
      if (err.status === 401) {
        localStorage.clear();
        navigate('/');
        return;
      }
      setInterviewsError(err.message || 'Failed to load interviews.');
    }
  }

  async function fetchData() {
    await Promise.all([fetchTasks(), fetchInterviews()]);
  }

  async function fetchTasksOnPolling() {
    try {
      const fetchedTasks = await getTasks();
      setTasks(fetchedTasks);
      setTasksError('');
    } catch (err) {
      if (err.status === 401) {
        localStorage.clear();
        navigate('/');
        return;
      }
      // Polling errors are silently swallowed; last-fetched data remains visible.
    }
  }

  async function fetchInterviewsOnPolling() {
    try {
      const fetchedInterviews = await getInterviews();
      setInterviews(fetchedInterviews);
      setInterviewsError('');
    } catch (err) {
      if (err.status === 401) {
        localStorage.clear();
        navigate('/');
        return;
      }
      // Polling errors are silently swallowed; last-fetched data remains visible.
    }
  }

  async function pollData() {
    await Promise.all([fetchTasksOnPolling(), fetchInterviewsOnPolling()]);
  }

  useEffect(() => {
    // Initial fetch — errors surfaced to the user
    fetchData();
    // Polling — errors silently swallowed per design spec
    const interval = setInterval(pollData, 4000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div style={PAGE_STYLE}>
      <header style={HEADER_STYLE}>
        <h1 style={HEADER_TITLE_STYLE}>Employer Dashboard</h1>
        <div style={HEADER_RIGHT_STYLE}>
          <span style={USERNAME_STYLE}>{user?.name || 'Employer'}</span>
          <button style={SIGNOUT_BTN_STYLE} onClick={handleSignOut}>
            Sign Out
          </button>
        </div>
      </header>

      <main style={CONTENT_STYLE}>
        <section style={SECTION_STYLE}>
          <h2 style={SECTION_TITLE_STYLE}>Create Task</h2>
          <TaskForm onSuccess={fetchTasks} />
        </section>

        <section style={SECTION_STYLE}>
          <h2 style={SECTION_TITLE_STYLE}>Live Task Monitor</h2>
          {tasksError && <p style={ERROR_STYLE}>{tasksError}</p>}
          <TaskList tasks={tasks} />
        </section>

        <section style={SECTION_STYLE}>
          <h2 style={SECTION_TITLE_STYLE}>Scheduled Interviews</h2>
          {interviewsError && <p style={ERROR_STYLE}>{interviewsError}</p>}
          {interviews.length === 0 ? (
            <p style={{ color: '#6b7280', fontStyle: 'italic' }}>No interviews scheduled.</p>
          ) : (
            <table style={TABLE_STYLE}>
              <thead>
                <tr>
                  <th style={TH_STYLE}>Candidate Name</th>
                  <th style={TH_STYLE}>Candidate Email</th>
                  <th style={TH_STYLE}>Mode</th>
                  <th style={TH_STYLE}>Scheduled At</th>
                  <th style={TH_STYLE}>Status</th>
                </tr>
              </thead>
              <tbody>
                {interviews.map((iv) => (
                  <tr key={iv.id}>
                    <td style={TD_STYLE}>{iv.candidate_name}</td>
                    <td style={TD_STYLE}>{iv.candidate_email}</td>
                    <td style={{ ...TD_STYLE, textTransform: 'capitalize' }}>
                      {iv.mode}
                    </td>
                    <td style={TD_STYLE}>
                      {iv.scheduled_at ? new Date(iv.scheduled_at).toLocaleString() : '—'}
                    </td>
                    <td style={TD_STYLE}>
                      <span style={STATUS_BADGE_STYLE[iv.status] || STATUS_BADGE_STYLE.scheduled}>
                        {iv.status}
                      </span>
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
