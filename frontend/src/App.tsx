import { Route, Routes } from 'react-router-dom';
import { AppShell } from '@/components/layout/AppShell';
import Dashboard from '@/pages/Dashboard';
import RunDetailPage from '@/pages/RunDetailPage';
import LeaderboardPage from '@/pages/LeaderboardPage';
import ComparePage from '@/pages/ComparePage';

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/runs/:runId" element={<RunDetailPage />} />
        <Route path="/compare" element={<ComparePage />} />
        <Route path="/leaderboard" element={<LeaderboardPage />} />
        <Route path="*" element={<Dashboard />} />
      </Routes>
    </AppShell>
  );
}
