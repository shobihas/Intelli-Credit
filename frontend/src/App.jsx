import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Layout from './components/Layout';
import HomePage from './pages/HomePage';
import CompanyPage from './pages/CompanyPage';
import DashboardPage from './pages/DashboardPage';
import AboutPage from './pages/AboutPage';
import TeamPage from './pages/TeamPage';
import AnalyzerPage from './pages/AnalyzerPage';
import ContactPage from './pages/ContactPage';
import LoginPage from './pages/LoginPage';
import ManagerDashboardPage from './pages/ManagerDashboardPage';
import AdminPage from './pages/AdminPage';

function App() {
  return (
    <Router future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AuthProvider>
        <Layout>
          <Routes>
            <Route path="/login" element={<LoginPage />} />

            <Route path="/manager" element={
              <ProtectedRoute roles={['manager']}><ManagerDashboardPage /></ProtectedRoute>
            } />
            <Route path="/admin" element={
              <ProtectedRoute roles={['tech_support']}><AdminPage /></ProtectedRoute>
            } />

            <Route path="/" element={<HomePage />} />
            <Route path="/company/:id" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/new-company" element={<ProtectedRoute><CompanyPage /></ProtectedRoute>} />
            <Route path="/about" element={<ProtectedRoute><AboutPage /></ProtectedRoute>} />
            <Route path="/team" element={<ProtectedRoute><TeamPage /></ProtectedRoute>} />
            <Route path="/analyzer" element={<ProtectedRoute><AnalyzerPage /></ProtectedRoute>} />
            <Route path="/contact" element={<ProtectedRoute><ContactPage /></ProtectedRoute>} />
          </Routes>
        </Layout>
      </AuthProvider>
    </Router>
  );
}

export default App;
