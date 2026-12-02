import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Login from './pages/Login.jsx';
import EmployerDashboard from './pages/EmployerDashboard.jsx';
import HRDashboard from './pages/HRDashboard.jsx';

function getUser() {
  try {
    return JSON.parse(localStorage.getItem('user'));
  } catch {
    return null;
  }
}

/**
 * PrivateRoute guards a route by:
 * - Redirecting unauthenticated users to /
 * - Redirecting authenticated users whose role doesn't match to their own dashboard
 * - Rendering children when the role matches
 */
function PrivateRoute({ requiredRole, children }) {
  const user = getUser();

  if (!user) {
    return <Navigate to="/" replace />;
  }

  if (user.role !== requiredRole) {
    return <Navigate to={`/${user.role}`} replace />;
  }

  return children;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route
          path="/employer"
          element={
            <PrivateRoute requiredRole="employer">
              <EmployerDashboard />
            </PrivateRoute>
          }
        />
        <Route
          path="/hr"
          element={
            <PrivateRoute requiredRole="hr">
              <HRDashboard />
            </PrivateRoute>
          }
        />
        {/* Catch-all: redirect unknown paths to login */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
