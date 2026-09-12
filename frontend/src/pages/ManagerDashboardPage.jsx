import React, { useState, useEffect, useCallback } from 'react';
import {
  ClipboardList, CheckCircle, XCircle, Clock, Mail, Phone,
  Building2, Briefcase, Hash, MessageSquare, Loader2, AlertTriangle, X, Users,
} from 'lucide-react';
import { getRegistrationRequests, decideRegistrationRequest, getMyTeam } from '../services/api';

const FILTERS = [
  { key: 'pending', label: 'Pending' },
  { key: 'approved', label: 'Approved' },
  { key: 'rejected', label: 'Rejected' },
  { key: null, label: 'All' },
];

export default function ManagerDashboardPage() {
  const [topTab, setTopTab] = useState('requests');
  const [requests, setRequests] = useState([]);
  const [filter, setFilter] = useState('pending');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeRequest, setActiveRequest] = useState(null);
  const [confirmAction, setConfirmAction] = useState(null); // { request, decision }
  const [reviewNote, setReviewNote] = useState('');
  const [deciding, setDeciding] = useState(false);

  const [team, setTeam] = useState([]);
  const [teamLoading, setTeamLoading] = useState(true);
  const [teamError, setTeamError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getRegistrationRequests(filter || undefined);
      setRequests(res.data);
      setError(null);
    } catch (err) {
      setError('Failed to load registration requests.');
    } finally {
      setLoading(false);
    }
  }, [filter]);

  const loadTeam = useCallback(async () => {
    setTeamLoading(true);
    try {
      const res = await getMyTeam();
      setTeam(res.data);
      setTeamError(null);
    } catch (err) {
      setTeamError('Failed to load your team.');
    } finally {
      setTeamLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { loadTeam(); }, [loadTeam]);

  const openConfirm = (request, decision) => {
    setReviewNote('');
    setConfirmAction({ request, decision });
  };

  const handleConfirmDecision = async () => {
    if (!confirmAction) return;
    setDeciding(true);
    try {
      await decideRegistrationRequest(confirmAction.request.id, confirmAction.decision, reviewNote);
      setConfirmAction(null);
      setActiveRequest(null);
      await load();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to record decision.');
    } finally {
      setDeciding(false);
    }
  };

  const counts = {
    pending: requests.filter((r) => r.status === 'pending').length,
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <div className="flex items-center justify-between flex-wrap gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 tracking-tight flex items-center gap-2.5">
            <ClipboardList className="h-6 w-6 text-navy-700" />
            Manager Dashboard
          </h1>
          <p className="text-navy-500 text-sm mt-1">Review onboarding requests and manage your team</p>
        </div>
      </div>

      <div className="flex space-x-1 card p-1 mb-6 w-fit overflow-x-auto">
        <button
          onClick={() => setTopTab('requests')}
          className={`px-4 py-2 rounded-lg text-[13px] font-semibold transition-all duration-150 whitespace-nowrap ${
            topTab === 'requests' ? 'bg-navy-900 text-white shadow-xs' : 'text-navy-500 hover:bg-navy-50'
          }`}
        >
          Requests
        </button>
        <button
          onClick={() => setTopTab('team')}
          className={`px-4 py-2 rounded-lg text-[13px] font-semibold transition-all duration-150 whitespace-nowrap ${
            topTab === 'team' ? 'bg-navy-900 text-white shadow-xs' : 'text-navy-500 hover:bg-navy-50'
          }`}
        >
          My Team ({team.length})
        </button>
      </div>

      {topTab === 'team' ? (
        teamLoading ? (
          <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 text-navy-400 animate-spin" /></div>
        ) : teamError ? (
          <div className="card p-12 text-center border-danger-200 bg-danger-50">
            <AlertTriangle className="h-10 w-10 text-danger-400 mx-auto mb-3" />
            <p className="text-danger-700 font-medium">{teamError}</p>
          </div>
        ) : team.length === 0 ? (
          <div className="card p-16 text-center">
            <Users className="h-12 w-12 text-navy-200 mx-auto mb-3" />
            <p className="text-navy-500">No employees are assigned to you yet.</p>
            <p className="text-navy-400 text-sm mt-1">Tech Support assigns employees to a Manager when provisioning their account.</p>
          </div>
        ) : (
          <div className="card overflow-hidden">
            <table className="table-clean">
              <thead>
                <tr><th>Employee</th><th>Department / Role</th><th>Status</th><th>Last Login</th></tr>
              </thead>
              <tbody>
                {team.map((member) => (
                  <tr key={member.id}>
                    <td>
                      <div className="font-semibold text-navy-900">{member.full_name}</div>
                      <div className="text-xs text-navy-500">{member.email}</div>
                    </td>
                    <td className="text-sm">{member.department || '—'}{member.designation ? ` · ${member.designation}` : ''}</td>
                    <td>
                      <span className={`badge ${member.is_active ? 'badge-success' : 'badge-neutral'}`}>
                        {member.is_active ? <CheckCircle className="h-3 w-3" /> : <XCircle className="h-3 w-3" />}
                        {member.is_active ? 'Active' : 'Disabled'}
                      </span>
                    </td>
                    <td className="text-sm text-navy-500">{member.last_login_at ? new Date(member.last_login_at).toLocaleDateString('en-IN') : 'Never'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      ) : (
      <>
      <div className="flex space-x-1 card p-1 mb-6 w-fit overflow-x-auto">
        {FILTERS.map((f) => (
          <button
            key={f.label}
            onClick={() => setFilter(f.key)}
            className={`px-4 py-2 rounded-lg text-[13px] font-semibold transition-all duration-150 whitespace-nowrap ${
              filter === f.key ? 'bg-navy-900 text-white shadow-xs' : 'text-navy-500 hover:bg-navy-50'
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="h-8 w-8 text-navy-400 animate-spin" />
        </div>
      ) : error ? (
        <div className="card p-12 text-center border-danger-200 bg-danger-50">
          <AlertTriangle className="h-10 w-10 text-danger-400 mx-auto mb-3" />
          <p className="text-danger-700 font-medium">{error}</p>
        </div>
      ) : requests.length === 0 ? (
        <div className="card p-16 text-center">
          <ClipboardList className="h-12 w-12 text-navy-200 mx-auto mb-3" />
          <p className="text-navy-500">No {filter || ''} registration requests.</p>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="table-clean">
            <thead>
              <tr>
                <th>Employee</th>
                <th>Department / Role</th>
                <th>Submitted</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {requests.map((r) => (
                <tr key={r.id} className="hover:bg-navy-50/50 transition cursor-pointer" onClick={() => setActiveRequest(r)}>
                  <td>
                    <div className="font-semibold text-navy-900">{r.full_name}</div>
                    <div className="text-xs text-navy-500">{r.email}</div>
                  </td>
                  <td className="text-sm">
                    {r.department || '—'}{r.designation ? ` · ${r.designation}` : ''}
                  </td>
                  <td className="text-sm text-navy-500">{new Date(r.created_at).toLocaleDateString('en-IN')}</td>
                  <td><StatusBadge status={r.status} /></td>
                  <td className="text-right">
                    {r.status === 'pending' && (
                      <div className="flex justify-end gap-2" onClick={(e) => e.stopPropagation()}>
                        <button onClick={() => openConfirm(r, 'approved')} className="btn-secondary !py-1.5 !px-3 !text-xs !border-success-200 !text-success-700 hover:!bg-success-50">
                          <CheckCircle className="h-3.5 w-3.5 mr-1" />Approve
                        </button>
                        <button onClick={() => openConfirm(r, 'rejected')} className="btn-secondary !py-1.5 !px-3 !text-xs !border-danger-200 !text-danger-700 hover:!bg-danger-50">
                          <XCircle className="h-3.5 w-3.5 mr-1" />Reject
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      </>
      )}

      {/* Detail Panel */}
      {activeRequest && (
        <Modal onClose={() => setActiveRequest(null)} title="Registration Request">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-navy-900">{activeRequest.full_name}</h3>
              <StatusBadge status={activeRequest.status} />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
              <DetailRow icon={Mail} label="Email" value={activeRequest.email} />
              <DetailRow icon={Phone} label="Phone" value={activeRequest.phone || 'N/A'} />
              <DetailRow icon={Building2} label="Department" value={activeRequest.department || 'N/A'} />
              <DetailRow icon={Briefcase} label="Designation" value={activeRequest.designation || 'N/A'} />
              <DetailRow icon={Hash} label="Employee Code" value={activeRequest.employee_code || 'N/A'} />
            </div>
            {activeRequest.note && (
              <div className="card-flat p-4">
                <p className="text-xs font-bold text-navy-500 uppercase tracking-wide mb-1.5 flex items-center gap-1.5">
                  <MessageSquare className="h-3.5 w-3.5" /> Note
                </p>
                <p className="text-sm text-navy-700">{activeRequest.note}</p>
              </div>
            )}
            {activeRequest.review_note && (
              <div className="card-flat p-4">
                <p className="text-xs font-bold text-navy-500 uppercase tracking-wide mb-1.5">Review Note</p>
                <p className="text-sm text-navy-700">{activeRequest.review_note}</p>
              </div>
            )}
            {activeRequest.status === 'pending' && (
              <div className="flex gap-3 pt-2">
                <button onClick={() => openConfirm(activeRequest, 'approved')} className="btn-primary flex-1 !bg-success-600 hover:!bg-success-700">
                  <CheckCircle className="h-4 w-4 mr-2" />Approve
                </button>
                <button onClick={() => openConfirm(activeRequest, 'rejected')} className="btn-secondary flex-1 !border-danger-200 !text-danger-700 hover:!bg-danger-50">
                  <XCircle className="h-4 w-4 mr-2" />Reject
                </button>
              </div>
            )}
          </div>
        </Modal>
      )}

      {/* Confirmation Dialog */}
      {confirmAction && (
        <Modal onClose={() => setConfirmAction(null)} title={confirmAction.decision === 'approved' ? 'Approve Request' : 'Reject Request'} small>
          <p className="text-sm text-navy-600 mb-4">
            {confirmAction.decision === 'approved' ? (
              <>Approve <strong className="text-navy-900">{confirmAction.request.full_name}</strong>'s registration? Tech Support will be able to provision their account.</>
            ) : (
              <>Reject <strong className="text-navy-900">{confirmAction.request.full_name}</strong>'s registration request?</>
            )}
          </p>
          <label className="form-label">Note (optional)</label>
          <textarea
            value={reviewNote}
            onChange={(e) => setReviewNote(e.target.value)}
            rows={3}
            className="form-input mb-4"
            placeholder={confirmAction.decision === 'approved' ? 'e.g., Confirmed with HR' : 'Reason for rejection'}
          />
          <div className="flex gap-3">
            <button onClick={() => setConfirmAction(null)} className="btn-secondary flex-1">Cancel</button>
            <button
              onClick={handleConfirmDecision}
              disabled={deciding}
              className={`flex-1 btn-primary ${confirmAction.decision === 'approved' ? '!bg-success-600 hover:!bg-success-700' : '!bg-danger-600 hover:!bg-danger-700'}`}
            >
              {deciding ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
              <span>Confirm {confirmAction.decision === 'approved' ? 'Approval' : 'Rejection'}</span>
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}

function StatusBadge({ status }) {
  const map = {
    pending: { cls: 'badge-warning', icon: Clock, label: 'Pending' },
    approved: { cls: 'badge-success', icon: CheckCircle, label: 'Approved' },
    rejected: { cls: 'badge-danger', icon: XCircle, label: 'Rejected' },
  };
  const s = map[status] || map.pending;
  const Icon = s.icon;
  return <span className={`badge ${s.cls}`}><Icon className="h-3 w-3" />{s.label}</span>;
}

function DetailRow({ icon: Icon, label, value }) {
  return (
    <div className="flex items-start gap-2.5">
      <Icon className="h-4 w-4 text-navy-400 mt-0.5 flex-shrink-0" />
      <div>
        <p className="text-xs text-navy-400">{label}</p>
        <p className="font-medium text-navy-800">{value}</p>
      </div>
    </div>
  );
}

function Modal({ title, children, onClose, small }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-navy-950/50 backdrop-blur-sm" onClick={onClose}>
      <div
        className={`bg-white rounded-2xl shadow-card-lg w-full ${small ? 'max-w-sm' : 'max-w-lg'} p-6 max-h-[90vh] overflow-y-auto`}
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
