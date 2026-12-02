const STATUS_STYLES = {
  pending: { backgroundColor: '#9ca3af', color: '#fff', padding: '2px 10px', borderRadius: '12px', display: 'inline-block', fontSize: '0.85em' },
  in_progress: { backgroundColor: '#3b82f6', color: '#fff', padding: '2px 10px', borderRadius: '12px', display: 'inline-block', fontSize: '0.85em' },
  completed: { backgroundColor: '#22c55e', color: '#fff', padding: '2px 10px', borderRadius: '12px', display: 'inline-block', fontSize: '0.85em' },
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

export default function TaskList({ tasks }) {
  if (!tasks || tasks.length === 0) {
    return <p style={{ color: '#6b7280', fontStyle: 'italic' }}>No tasks found.</p>;
  }

  return (
    <table style={TABLE_STYLE}>
      <thead>
        <tr>
          <th style={TH_STYLE}>Title</th>
          <th style={TH_STYLE}>Assigned To</th>
          <th style={TH_STYLE}>Status</th>
          <th style={TH_STYLE}>Progress Note</th>
          <th style={TH_STYLE}>Last Updated</th>
        </tr>
      </thead>
      <tbody>
        {tasks.map((task) => (
          <tr key={task.id}>
            <td style={TD_STYLE}>{task.title}</td>
            <td style={TD_STYLE}>{task.assigned_to_name || '—'}</td>
            <td style={TD_STYLE}>
              <span style={STATUS_STYLES[task.status] || STATUS_STYLES.pending}>
                {task.status}
              </span>
            </td>
            <td style={TD_STYLE}>{task.progress_note || '—'}</td>
            <td style={TD_STYLE}>
              {task.updated_at ? new Date(task.updated_at).toLocaleString() : '—'}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
