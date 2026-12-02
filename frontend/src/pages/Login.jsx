import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { login } from '../api.js';

const styles = {
  container: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: '100vh',
    backgroundColor: '#f5f5f5',
    fontFamily: 'sans-serif',
  },
  card: {
    backgroundColor: '#fff',
    padding: '2.5rem',
    borderRadius: '8px',
    boxShadow: '0 2px 12px rgba(0,0,0,0.1)',
    width: '100%',
    maxWidth: '400px',
  },
  heading: {
    margin: '0 0 1.5rem',
    fontSize: '1.6rem',
    fontWeight: 700,
    textAlign: 'center',
    color: '#1a1a2e',
  },
  label: {
    display: 'block',
    marginBottom: '0.3rem',
    fontSize: '0.9rem',
    fontWeight: 600,
    color: '#333',
  },
  input: {
    display: 'block',
    width: '100%',
    padding: '0.6rem 0.8rem',
    marginBottom: '1.1rem',
    fontSize: '1rem',
    border: '1px solid #ccc',
    borderRadius: '4px',
    boxSizing: 'border-box',
  },
  button: {
    display: 'block',
    width: '100%',
    padding: '0.75rem',
    fontSize: '1rem',
    fontWeight: 600,
    backgroundColor: '#4f46e5',
    color: '#fff',
    border: 'none',
    borderRadius: '4px',
    cursor: 'pointer',
  },
  buttonDisabled: {
    opacity: 0.6,
    cursor: 'not-allowed',
  },
  error: {
    marginTop: '1rem',
    padding: '0.6rem 0.8rem',
    backgroundColor: '#fee2e2',
    color: '#b91c1c',
    borderRadius: '4px',
    fontSize: '0.9rem',
  },
};

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(email, password);
      localStorage.setItem('user', JSON.stringify(user));
      if (user.role === 'employer') {
        navigate('/employer');
      } else if (user.role === 'hr') {
        navigate('/hr');
      } else {
        setError('Unknown role. Please contact support.');
      }
    } catch (err) {
      setError(err.message || 'Invalid credentials');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={styles.container}>
      <div style={styles.card}>
        <h1 style={styles.heading}>Salarite VHR</h1>
        <form onSubmit={handleSubmit} noValidate>
          <label style={styles.label} htmlFor="email">
            Email
          </label>
          <input
            id="email"
            style={styles.input}
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            required
            autoComplete="email"
          />

          <label style={styles.label} htmlFor="password">
            Password
          </label>
          <input
            id="password"
            style={styles.input}
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="••••••••"
            required
            autoComplete="current-password"
          />

          <button
            type="submit"
            style={loading ? { ...styles.button, ...styles.buttonDisabled } : styles.button}
            disabled={loading}
          >
            {loading ? 'Signing in…' : 'Sign In'}
          </button>

          {error && <div style={styles.error}>{error}</div>}
        </form>
      </div>
    </div>
  );
}
