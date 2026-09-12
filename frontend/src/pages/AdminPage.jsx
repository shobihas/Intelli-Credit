import React, { useState, useEffect, useCallback } from 'react';
import {
  Settings, UserCog, UserPlus, Key, CheckCircle, XCircle,
  Loader2, AlertTriangle, X, Copy, Check, ShieldCheck, Ban, History,
} from 'lucide-react';
import {
  getUsers, createUser, updateUser, resetUserPassword, getRegistrationRequests, getActivityLogs,
} from '../services/api';

const ROLE_LABEL = { employee: 'Employee', manager: 'Manager', tech_support: 'Tech Support' };

const ACTION_LABEL = {
  login: 'Signed in',
  approved_request: 'Approved request',
  rejected_request: 'Rejected request',
  create_user: 'Created account',
  update_user: 'Updated account',
  reset_password: 'Reset password',
};

function randomPassword() {
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$';
  let out = '';
  for (let i = 0; i < 12; i++) out += chars[Math.floor(Math.random() * chars.length)];
  return out;
}

export default function AdminPage() {
  const [tab, setTab] = useState('provisioning');
  const [users, setUsers] = useState([]);
  const [approvedRequests, setApprovedRequests] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [provisionTarget, setProvisionTarget] = useState(null); // registration request being provisioned
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [editUser, setEditUser] = useState(null);
  const [resetTarget, setResetTarget] = useState(null);
  const [createdCredential, setCreatedCredential] = useState(null); // { email, password } shown once

  const managers = users.filter((u) => u.role === 'manager');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [usersRes, requestsRes, logsRes] = await Promise.all([
        getUsers(),
        getRegistrationRequests('approved'),
        getActivityLogs(),
      ]);
      setUsers(usersRes.data);
      setApprovedRequests(requestsRes.data.filter((r) => !r.account_created));
      setLogs(logsRes.data);
      setError(null);
    } catch (err) {
      setError('Failed to load accounts. Ensure you are signed in as Tech Support.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <div className="flex items-center justify-between flex-wrap gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 tracking-tight flex items-center gap-2.5">
            <Settings className="h-6 w-6 text-navy-700" />
            Account Administration
          </h1>
          <p className="text-navy-500 text-sm mt-1">Provision logins, manage roles, and reset credentials</p>
        </div>
        <button onClick={() => setCreateModalOpen(true)} className="btn-primary">
          <UserPlus className="h-4 w-4 mr-2" />New Account
        </button>
      </div>

      <div className="flex space-x-1 card p-1 mb-6 w-fit overflow-x-auto">
        <TabButton active={tab === 'provisioning'} onClick={() => setTab('provisioning')} label={`Pending Provisioning (${approvedRequests.length})`} />
        <TabButton active={tab === 'users'} onClick={() => setTab('users')} label={`All Users (${users.length})`} />
        <TabButton active={tab === 'logs'} onClick={() => setTab('logs')} label="Activity Log" />
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 text-navy-400 animate-spin" /></div>
      ) : error ? (
        <div className="card p-12 text-center border-danger-200 bg-danger-50">
          <AlertTriangle className="h-10 w-10 text-danger-400 mx-auto mb-3" />
          <p className="text-danger-700 font-medium">{error}</p>
        </div>
      ) : tab === 'provisioning' ? (
        approvedRequests.length === 0 ? (
          <div className="card p-16 text-center">
            <ShieldCheck className="h-12 w-12 text-navy-200 mx-auto mb-3" />
            <p className="text-navy-500">No approved requests awaiting account provisioning.</p>
          </div>
        ) : (
          <div className="card overflow-hidden">
            <table className="table-clean">
              <thead>
                <tr><th>Employee</th><th>Department / Role</th><th>Approved</th><th></th></tr>
              </thead>
              <tbody>
                {approvedRequests.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <div className="font-semibold text-navy-900">{r.full_name}</div>
                      <div className="text-xs text-navy-500">{r.email}</div>
                    </td>
                    <td className="text-sm">{r.department || '—'}{r.designation ? ` · ${r.designation}` : ''}</td>
                    <td className="text-sm text-navy-500">{r.reviewed_at ? new Date(r.reviewed_at).toLocaleDateString('en-IN') : '—'}</td>
                    <td className="text-right">
                      <button onClick={() => setProvisionTarget(r)} className="btn-primary !py-1.5 !px-3 !text-xs">
                        <Key className="h-3.5 w-3.5 mr-1" />Create Login
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      ) : tab === 'users' ? (
        users.length === 0 ? (
          <div className="card p-16 text-center">
            <UserCog className="h-12 w-12 text-navy-200 mx-auto mb-3" />
            <p className="text-navy-500">No user accounts yet.</p>
          </div>
        ) : (
          <div className="card overflow-hidden">
            <table className="table-clean">
              <thead>
                <tr><th>User</th><th>Role</th><th>Manager</th><th>Department</th><th>Status</th><th>Last Login</th><th></th></tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>
                      <div className="font-semibold text-navy-900">{u.full_name}</div>
                      <div className="text-xs text-navy-500">{u.email}</div>
                    </td>
                    <td><RoleBadge role={u.role} /></td>
                    <td className="text-sm text-navy-600">{u.manager_name || '—'}</td>
                    <td className="text-sm">{u.department || '—'}</td>
                    <td>
                      <span className={`badge ${u.is_active ? 'badge-success' : 'badge-neutral'}`}>
                        {u.is_active ? <CheckCircle className="h-3 w-3" /> : <Ban className="h-3 w-3" />}
                        {u.is_active ? 'Active' : 'Disabled'}
                      </span>
                    </td>
                    <td className="text-sm text-navy-500">{u.last_login_at ? new Date(u.last_login_at).toLocaleDateString('en-IN') : 'Never'}</td>
                    <td className="text-right">
                      <div className="flex justify-end gap-2">
                        <button onClick={() => setEditUser(u)} className="btn-ghost !py-1.5 !px-2.5 !text-xs">Edit</button>
                        <button onClick={() => setResetTarget(u)} className="btn-ghost !py-1.5 !px-2.5 !text-xs">Reset Password</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      ) : logs.length === 0 ? (
        <div className="card p-16 text-center">
          <History className="h-12 w-12 text-navy-200 mx-auto mb-3" />
          <p className="text-navy-500">No activity recorded yet.</p>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="table-clean">
            <thead>
              <tr><th>When</th><th>Actor</th><th>Action</th><th>Target</th><th>Details</th></tr>
            </thead>
            <tbody>
              {logs.map((log) => (
                <tr key={log.id}>
                  <td className="text-sm text-navy-500 whitespace-nowrap">{new Date(log.created_at).toLocaleString('en-IN')}</td>
                  <td>
                    <div className="font-medium text-navy-900 text-sm">{log.actor_name || 'Unknown'}</div>
                    {log.actor_role && <span className="badge badge-neutral !text-[10px] !py-0.5 !px-1.5 mt-0.5">{ROLE_LABEL[log.actor_role] || log.actor_role}</span>}
                  </td>
                  <td className="text-sm text-navy-700">{ACTION_LABEL[log.action] || log.action}</td>
                  <td className="text-sm text-navy-600">{log.target_label || '—'}</td>
                  <td className="text-sm text-navy-500">{log.details || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {provisionTarget && (
        <ProvisionModal
          request={provisionTarget}
          managers={managers}
          onClose={() => setProvisionTarget(null)}
          onCreated={(email, password) => { setProvisionTarget(null); setCreatedCredential({ email, password }); load(); }}
        />
      )}
      {createModalOpen && (
        <CreateUserModal
          managers={managers}
          onClose={() => setCreateModalOpen(false)}
          onCreated={(email, password) => { setCreateModalOpen(false); setCreatedCredential({ email, password }); load(); }}
        />
      )}
      {editUser && (
        <EditUserModal user={editUser} managers={managers} onClose={() => setEditUser(null)} onSaved={() => { setEditUser(null); load(); }} />
      )}
      {resetTarget && (
        <ResetPasswordModal
          user={resetTarget}
          onClose={() => setResetTarget(null)}
          onDone={(password) => { setResetTarget(null); setCreatedCredential({ email: resetTarget.email, password }); }}
        />
      )}
      {createdCredential && (
        <CredentialModal credential={createdCredential} onClose={() => setCreatedCredential(null)} />
      )}
    </div>
  );
}

function TabButton({ active, onClick, label }) {
  return (
    <button
      onClick={onClick}
      className={`px-4 py-2 rounded-lg text-[13px] font-semibold transition-all duration-150 whitespace-nowrap ${
        active ? 'bg-navy-900 text-white shadow-xs' : 'text-navy-500 hover:bg-navy-50'
      }`}
    >
      {label}
    </button>
  );
}

function RoleBadge({ role }) {
  const cls = role === 'tech_support' ? 'badge-info' : role === 'manager' ? 'badge-warning' : 'badge-neutral';
  return <span className={`badge ${cls}`}>{ROLE_LABEL[role] || role}</span>;
}

function Modal({ title, children, onClose, small }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-navy-950/50 backdrop-blur-sm" onClick={onClose}>
      <div
        className={`bg-white rounded-2xl shadow-card-lg w-full ${small ? 'max-w-sm' : 'max-w-md'} p-6 max-h-[90vh] overflow-y-auto`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-base font-bold text-navy-900">{title}</h3>
          <button onClick={onClose} className="p-1.5 rounded-lg text-navy-400 hover:bg-navy-50 hover:text-navy-700 transition">
            <X className="h-4 w-4" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

function ProvisionModal({ request, managers, onClose, onCreated }) {
  const [role, setRole] = useState('employee');
  const [managerId, setManagerId] = useState('');
  const [password, setPassword] = useState(randomPassword());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    setLoading(true);
    setError('');
    try {
      await createUser({
        full_name: request.full_name,
        email: request.email,
        password,
        role,
        department: request.department,
        designation: request.designation,
        registration_request_id: request.id,
        manager_id: role === 'employee' && managerId ? managerId : null,
      });
      onCreated(request.email, password);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create account.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal title="Create Login Account" onClose={onClose}>
      <div className="space-y-4">
        {error && <div className="p-3 bg-danger-50 border border-danger-200 rounded-lg text-sm text-danger-700">{error}</div>}
        <div className="card-flat p-3 text-sm">
          <p className="font-semibold text-navy-900">{request.full_name}</p>
          <p className="text-navy-500">{request.email}</p>
        </div>
        <div>
          <label className="form-label">Assign Role</label>
          <select value={role} onChange={(e) => setRole(e.target.value)} className="form-input">
            <option value="employee">Employee</option>
            <option value="manager">Manager</option>
          </select>
        </div>
        {role === 'employee' && (
          <div>
            <label className="form-label">Assign Manager</label>
            <select value={managerId} onChange={(e) => setManagerId(e.target.value)} className="form-input">
              <option value="">No manager assigned</option>
              {managers.map((m) => <option key={m.id} value={m.id}>{m.full_name}</option>)}
            </select>
            {managers.length === 0 && <p className="form-hint">No Manager accounts exist yet — create one first if you want to assign a team.</p>}
          </div>
        )}
        <div>
          <label className="form-label">Temporary Password</label>
          <div className="flex gap-2">
            <input value={password} onChange={(e) => setPassword(e.target.value)} className="form-input font-mono" />
            <button type="button" onClick={() => setPassword(randomPassword())} className="btn-secondary !px-3 whitespace-nowrap">Generate</button>
          </div>
          <p className="form-hint">Share this with the employee securely — it won't be shown again after creation.</p>
        </div>
        <button onClick={handleSubmit} disabled={loading || !password} className="btn-primary w-full">
          {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Key className="h-4 w-4 mr-2" />}
          Create Account
        </button>
      </div>
    </Modal>
  );
}

function CreateUserModal({ managers, onClose, onCreated }) {
  const [form, setForm] = useState({ full_name: '', email: '', role: 'employee', department: '', designation: '', manager_id: '' });
  const [password, setPassword] = useState(randomPassword());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    if (!form.full_name.trim() || !form.email.trim() || !password) {
      setError('Full name, email, and password are required.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      await createUser({ ...form, password, manager_id: form.role === 'employee' && form.manager_id ? form.manager_id : null });
      onCreated(form.email, password);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create account.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal title="Create New Account" onClose={onClose}>
      <div className="space-y-4">
        {error && <div className="p-3 bg-danger-50 border border-danger-200 rounded-lg text-sm text-danger-700">{error}</div>}
        <div>
          <label className="form-label">Full Name</label>
          <input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="form-input" placeholder="Full name" />
        </div>
        <div>
          <label className="form-label">Email</label>
          <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="form-input" placeholder="user@company.com" />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="form-label">Department</label>
            <input value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} className="form-input" />
          </div>
          <div>
            <label className="form-label">Designation</label>
            <input value={form.designation} onChange={(e) => setForm({ ...form, designation: e.target.value })} className="form-input" />
          </div>
        </div>
        <div>
          <label className="form-label">Role</label>
          <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} className="form-input">
            <option value="employee">Employee</option>
            <option value="manager">Manager</option>
            <option value="tech_support">Tech Support</option>
          </select>
        </div>
        {form.role === 'employee' && (
          <div>
            <label className="form-label">Assign Manager</label>
            <select value={form.manager_id} onChange={(e) => setForm({ ...form, manager_id: e.target.value })} className="form-input">
              <option value="">No manager assigned</option>
              {managers.map((m) => <option key={m.id} value={m.id}>{m.full_name}</option>)}
            </select>
          </div>
        )}
        <div>
          <label className="form-label">Temporary Password</label>
          <div className="flex gap-2">
            <input value={password} onChange={(e) => setPassword(e.target.value)} className="form-input font-mono" />
            <button type="button" onClick={() => setPassword(randomPassword())} className="btn-secondary !px-3 whitespace-nowrap">Generate</button>
          </div>
        </div>
        <button onClick={handleSubmit} disabled={loading} className="btn-primary w-full">
          {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <UserPlus className="h-4 w-4 mr-2" />}
          Create Account
        </button>
      </div>
    </Modal>
  );
}

function EditUserModal({ user, managers, onClose, onSaved }) {
  const [role, setRole] = useState(user.role);
  const [managerId, setManagerId] = useState(user.manager_id || '');
  const [isActive, setIsActive] = useState(user.is_active);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    setLoading(true);
    setError('');
    try {
      await updateUser(user.id, {
        role, is_active: isActive,
        manager_id: role === 'employee' ? (managerId || null) : null,
      });
      onSaved();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update account.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal title={`Edit ${user.full_name}`} onClose={onClose} small>
      <div className="space-y-4">
        {error && <div className="p-3 bg-danger-50 border border-danger-200 rounded-lg text-sm text-danger-700">{error}</div>}
        <div>
          <label className="form-label">Role</label>
          <select value={role} onChange={(e) => setRole(e.target.value)} className="form-input">
            <option value="employee">Employee</option>
            <option value="manager">Manager</option>
            <option value="tech_support">Tech Support</option>
          </select>
        </div>
        {role === 'employee' && (
          <div>
            <label className="form-label">Assign Manager</label>
            <select value={managerId} onChange={(e) => setManagerId(e.target.value)} className="form-input">
              <option value="">No manager assigned</option>
              {managers.map((m) => <option key={m.id} value={m.id}>{m.full_name}</option>)}
            </select>
          </div>
        )}
        <label className="flex items-center gap-2.5 cursor-pointer">
          <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} className="h-4 w-4 rounded border-navy-300 text-navy-900 focus:ring-navy-900/30" />
          <span className="text-sm font-medium text-navy-700">Account active</span>
        </label>
        <button onClick={handleSubmit} disabled={loading} className="btn-primary w-full">
          {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
          Save Changes
        </button>
      </div>
    </Modal>
  );
}

function ResetPasswordModal({ user, onClose, onDone }) {
  const [password, setPassword] = useState(randomPassword());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    setLoading(true);
    setError('');
    try {
      await resetUserPassword(user.id, password);
      onDone(password);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to reset password.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal title={`Reset Password — ${user.full_name}`} onClose={onClose} small>
      <div className="space-y-4">
        {error && <div className="p-3 bg-danger-50 border border-danger-200 rounded-lg text-sm text-danger-700">{error}</div>}
        <div>
          <label className="form-label">New Password</label>
          <div className="flex gap-2">
            <input value={password} onChange={(e) => setPassword(e.target.value)} className="form-input font-mono" />
            <button type="button" onClick={() => setPassword(randomPassword())} className="btn-secondary !px-3 whitespace-nowrap">Generate</button>
          </div>
        </div>
        <button onClick={handleSubmit} disabled={loading || !password} className="btn-primary w-full">
          {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Key className="h-4 w-4 mr-2" />}
          Reset Password
        </button>
      </div>
    </Modal>
  );
}

function CredentialModal({ credential, onClose }) {
  const [copied, setCopied] = useState(false);
  const handleCopy = () => {
    navigator.clipboard.writeText(`Email: ${credential.email}\nPassword: ${credential.password}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <Modal title="Account Credentials" onClose={onClose} small>
      <div className="space-y-4">
        <div className="flex items-start gap-2.5 p-3 bg-warning-50 border border-warning-200 rounded-lg">
          <AlertTriangle className="h-4 w-4 text-warning-600 flex-shrink-0 mt-0.5" />
          <p className="text-xs text-warning-800">This password is shown once. Share it securely with the user.</p>
        </div>
        <div className="card-flat p-4 space-y-2 font-mono text-sm">
          <div><span className="text-navy-400">Email:</span> <span className="text-navy-900">{credential.email}</span></div>
          <div><span className="text-navy-400">Password:</span> <span className="text-navy-900">{credential.password}</span></div>
        </div>
        <button onClick={handleCopy} className="btn-secondary w-full">
          {copied ? <Check className="h-4 w-4 mr-2 text-success-600" /> : <Copy className="h-4 w-4 mr-2" />}
          {copied ? 'Copied' : 'Copy Credentials'}
        </button>
        <button onClick={onClose} className="btn-primary w-full">Done</button>
      </div>
    </Modal>
  );
}
