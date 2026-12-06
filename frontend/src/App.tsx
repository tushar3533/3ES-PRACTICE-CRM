import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { AppShell } from './components/layout/AppShell';
import { LoginPage } from './pages/auth/LoginPage';
import { BootstrapPage } from './pages/auth/BootstrapPage';
import { AdminDashboard } from './pages/dashboards/AdminDashboard';
import { PracticeDashboard } from './pages/dashboards/PracticeDashboard';
import { StaffDashboard } from './pages/dashboards/StaffDashboard';
import { ClientPortalPage } from './pages/dashboards/ClientPortalPage';
import { ClientsPage } from './pages/clients/ClientsPage';
import { WorkflowsPage } from './pages/workflows/WorkflowsPage';
import { TasksPage } from './pages/tasks/TasksPage';
import { DocumentsPage } from './pages/documents/DocumentsPage';
import { XeroPage } from './pages/xero/XeroPage';
import { HmrcPage } from './pages/hmrc/HmrcPage';
import { TimeLogPage } from './pages/timelogs/TimeLogPage';
import { ResourcesPage } from './pages/resources/ResourcesPage';
import { ToolsPage } from './pages/tools/ToolsPage';
import { EmailsPage } from './pages/communications/EmailsPage';
import { StaffPage } from './pages/staff/StaffPage';
import { SettingsPage } from './pages/settings/SettingsPage';
import { ReportsPage } from './pages/reports/ReportsPage';
import { ParityModulesPage } from './pages/ParityModulesPage';
import { ClientDossierPage } from './pages/clients/ClientDossierPage';
import { ClientServicesPage } from './pages/clients/ClientServicesPage';

const Protected: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading, needsBootstrap } = useAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center text-sm text-slate-500">Loading 3ES Practice Intelligence...</div>;
  if (needsBootstrap) return <Navigate to="/bootstrap" replace />;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

const HomeRedirect: React.FC = () => {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (user.role === 'admin') return <Navigate to="/admin/home" replace />;
  if (user.role === 'practice') return <Navigate to="/practice/home" replace />;
  if (user.role === 'staff') return <Navigate to="/staff/home" replace />;
  return <Navigate to="/client/portal" replace />;
};

export const App: React.FC = () => (
  <AuthProvider>
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/bootstrap" element={<BootstrapPage />} />
        <Route path="/" element={<Protected><AppShell /></Protected>}>
          <Route index element={<HomeRedirect />} />
          <Route path="admin/home" element={<AdminDashboard />} />
          <Route path="practice/home" element={<PracticeDashboard />} />
          <Route path="staff/home" element={<StaffDashboard />} />
          <Route path="client/portal" element={<ClientPortalPage />} />
          <Route path="practice/workflow" element={<WorkflowsPage />} />
          <Route path="practice/tasks" element={<TasksPage />} />
          <Route path="practice/clients" element={<ClientsPage />} />
          <Route path="practice/client-dossier" element={<ClientDossierPage />} />
          <Route path="practice/client-services" element={<ClientServicesPage />} />
          <Route path="practice/documents" element={<DocumentsPage />} />
          <Route path="practice/xero" element={<XeroPage />} />
          <Route path="practice/hmrc" element={<HmrcPage />} />
          <Route path="practice/timelog" element={<TimeLogPage />} />
          <Route path="practice/resources" element={<ResourcesPage />} />
          <Route path="practice/tools" element={<ToolsPage />} />
          <Route path="practice/emails" element={<EmailsPage />} />
          <Route path="practice/staff" element={<StaffPage />} />
          <Route path="practice/reports" element={<ReportsPage />} />
          <Route path="practice/settings" element={<SettingsPage />} />
          <Route path="practice/parity" element={<ParityModulesPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </AuthProvider>
);

export default App;
