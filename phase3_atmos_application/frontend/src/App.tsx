import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { LandingPage } from './pages/LandingPage';
import { OverviewPage } from './pages/OverviewPage';
import { LabPage } from './pages/LabPage';
import { EvaluationPage } from './pages/EvaluationPage';
import { DatasetPage } from './pages/DatasetPage';
import { AboutPage } from './pages/AboutPage';
import { api } from './services/api';
import {
  DatasetOverview,
  HealthResponse,
  ResearchSummary,
  ROIListItem,
  TabKey,
} from './types/api';

const routeTabs: Record<string, TabKey> = {
  '/': 'landing',
  '/overview': 'overview',
  '/lab': 'lab',
  '/evaluation': 'evaluation',
  '/dataset': 'dataset',
  '/about': 'about',
};

const tabRoutes: Record<TabKey, string> = {
  landing: '/',
  overview: '/overview',
  lab: '/lab',
  evaluation: '/evaluation',
  dataset: '/dataset',
  about: '/about',
};

function getLocationTab(): TabKey {
  return routeTabs[window.location.pathname] ?? 'landing';
}

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabKey>(getLocationTab);
  const [selectedROIId, setSelectedROIId] = useState<string>(
    () => new URLSearchParams(window.location.search).get('roi') ?? 'roi206315',
  );
  const selectedROIRef = useRef(selectedROIId);
  const [summary, setSummary] = useState<ResearchSummary | null>(null);
  const summaryRef = useRef<ResearchSummary | null>(null);
  summaryRef.current = summary;
  const [dataset, setDataset] = useState<DatasetOverview | null>(null);
  const [rois, setROIs] = useState<ROIListItem[]>([]);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [isConnected, setIsConnected] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    try {
      const [healthData, summaryData, roisData, datasetData] = await Promise.all([
        api.getHealth(),
        api.getSummary(),
        api.getROIs(),
        api.getDatasetOverview(),
      ]);
      setHealth(healthData);
      setSummary(summaryData);
      setROIs(roisData);
      setDataset(datasetData);
      setIsConnected(true);
      if (!roisData.some((roi) => roi.roi_id === selectedROIRef.current)) {
        const defaultROI = roisData[0]?.roi_id ?? '';
        selectedROIRef.current = defaultROI;
        setSelectedROIId(defaultROI);
      }
    } catch (err) {
      console.error('Failed to load ATMOS research data:', err);
      setIsConnected(false);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    selectedROIRef.current = selectedROIId;
  }, [selectedROIId]);

  useEffect(() => {
    void loadData();
    const interval = window.setInterval(async () => {
      try {
        const healthData = await api.getHealth();
        setHealth(healthData);
        setIsConnected(true);
        // Automatically fetch full dataset & summary when connection is restored
        if (!summaryRef.current) {
          void loadData();
        }
      } catch {
        setIsConnected(false);
      }
    }, 4000);
    return () => window.clearInterval(interval);
  }, [loadData]);

  useEffect(() => {
    const onPopState = () => {
      setActiveTab(getLocationTab());
      const roiId = new URLSearchParams(window.location.search).get('roi');
      if (roiId) setSelectedROIId(roiId);
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  const navigateTab = (tab: TabKey, roiId?: string) => {
    setActiveTab(tab);
    if (roiId) {
      setSelectedROIId(roiId);
    }
    const query = tab === 'lab' && roiId
      ? `?roi=${encodeURIComponent(roiId)}`
      : '';
    window.history.pushState(null, '', `${tabRoutes[tab]}${query}`);
  };

  const handleSelectROI = (roiId: string) => {
    setSelectedROIId(roiId);
    const query = `?roi=${encodeURIComponent(roiId)}`;
    window.history.replaceState(null, '', `${window.location.pathname}${query}`);
  };

  // When on the landing page, display the full-bleed immersive orbital experience
  if (activeTab === 'landing') {
    return <LandingPage onNavigateTab={navigateTab} />;
  }

  // Research Workspace layout (Overview, Lab, Evaluation, Dataset, About)
  return (
    <div className="flex min-h-screen flex-col bg-[#09090b] text-[#fafafa] md:flex-row">
      <Sidebar activeTab={activeTab} onSelectTab={navigateTab} />
      <div className="flex min-h-screen min-w-0 flex-1 flex-col">
        <TopBar
          activeTab={activeTab}
          isConnected={isConnected}
          isLoading={isLoading}
          device={health?.device}
          onRefresh={() => void loadData()}
        />
        <main className="w-full flex-1 px-4 py-5 md:px-7 md:py-6">
          {activeTab === 'overview' && (
            <OverviewPage
              summary={summary}
              rois={rois}
              isLoading={isLoading}
              onNavigateTab={navigateTab}
              onSelectROI={handleSelectROI}
            />
          )}
          {activeTab === 'lab' && (
            <LabPage rois={rois} selectedROIId={selectedROIId} onSelectROI={handleSelectROI} />
          )}
          {activeTab === 'evaluation' && (
            <EvaluationPage summary={summary} dataset={dataset} isLoading={isLoading} />
          )}
          {activeTab === 'dataset' && (
            <DatasetPage
              dataset={dataset}
              isLoading={isLoading}
              onSelectROI={handleSelectROI}
              onNavigateTab={navigateTab}
            />
          )}
          {activeTab === 'about' && <AboutPage />}
        </main>
      </div>
    </div>
  );
};

export default App;
