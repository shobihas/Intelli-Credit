import React from 'react';
import { Navigate } from 'react-router-dom';
import { Loader2, ShieldAlert } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function ProtectedRoute({ roles, children }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <Loader2 className="h-8 w-8 text-navy-400 animate-spin" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (roles && !roles.includes(user.role)) {
    return (
      <div className="max-w-lg mx-auto text-center py-24 px-4">
        <div className="inline-flex items-center justify-center p-3 bg-danger-50 rounded-xl mb-4">
          <ShieldAlert className="h-8 w-8 text-danger-600" />
        </div>
        <h2 className="text-xl font-bold text-navy-900 mb-2">Access Restricted</h2>
        <p className="text-navy-500 text-sm">
          Your account role does not have permission to view this page.
        </p>
      </div>
    );
  }

  return children;
}
