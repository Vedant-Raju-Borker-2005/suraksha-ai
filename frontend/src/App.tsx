import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppProvider } from "./context/AppContext";
import { Layout } from "./components/Layout";
import { LandingPage } from "./pages/LandingPage";
import { CommandCentrePage } from "./pages/CommandCentrePage";
import { CollisionIntelligencePage } from "./pages/CollisionIntelligencePage";
import { NearMissAnalyticsPage } from "./pages/NearMissAnalyticsPage";
import { WhatIfSimulatorPage } from "./pages/WhatIfSimulatorPage";
import { RoadSafetyMapPage } from "./pages/RoadSafetyMapPage";
import { AuthorityDashboardPage } from "./pages/AuthorityDashboardPage";
import { SettingsPage } from "./pages/SettingsPage";

export function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/command-centre" element={<CommandCentrePage />} />
            <Route path="/collision-intelligence" element={<CollisionIntelligencePage />} />
            <Route path="/near-miss-analytics" element={<NearMissAnalyticsPage />} />
            <Route path="/simulator" element={<WhatIfSimulatorPage />} />
            <Route path="/safety-map" element={<RoadSafetyMapPage />} />
            <Route path="/authority" element={<AuthorityDashboardPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </AppProvider>
  );
}

export default App;

