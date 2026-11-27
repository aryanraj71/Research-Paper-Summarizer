import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import UploadPapers from './pages/UploadPapers';
import Summaries from './pages/Summaries';
import SummaryComparison from './pages/SummaryComparison';
import Comparison from './pages/Comparison';
import ResearchGaps from './pages/ResearchGaps';
import Reports from './pages/Reports';
import apiClient from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [systemStatus, setSystemStatus] = useState('connecting');
  const [selectedPaperForSummary, setSelectedPaperForSummary] = useState(null);
  const [comparisonForReport, setComparisonForReport] = useState(null);
  const [comparePaperId, setComparePaperId] = useState('');

  useEffect(() => {
    // Health check ping
    const checkHealth = async () => {
      try {
        await apiClient.get('/health', { timeout: 3000 });
        setSystemStatus('healthy');
      } catch (err) {
        setSystemStatus('error');
      }
    };
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  const renderActivePage = () => {
    switch (activeTab) {
      case 'dashboard':
        return <Dashboard setActiveTab={setActiveTab} />;
      case 'upload':
        return (
          <UploadPapers
            setActiveTab={setActiveTab}
            setSelectedPaperForSummary={setSelectedPaperForSummary}
          />
        );
      case 'summaries':
        return (
          <Summaries
            selectedPaperForSummary={selectedPaperForSummary}
            setActiveTab={setActiveTab}
            setComparePaperId={setComparePaperId}
          />
        );
      case 'summary-compare':
        return <SummaryComparison comparePaperId={comparePaperId} setActiveTab={setActiveTab} />;
      case 'comparison':
        return (
          <Comparison
            setActiveTab={setActiveTab}
            setComparisonForReport={setComparisonForReport}
          />
        );
      case 'gaps':
        return <ResearchGaps />;
      case 'reports':
        return <Reports comparisonForReport={comparisonForReport} />;
      default:
        return <Dashboard setActiveTab={setActiveTab} />;
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-800">
      <Navbar systemStatus={systemStatus} />
      <div className="flex-1 flex max-w-7xl w-full mx-auto">
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
        <main className="flex-1 p-6 lg:p-8 overflow-y-auto">
          {renderActivePage()}
        </main>
      </div>
    </div>
  );
}
