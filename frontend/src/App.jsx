import { useEffect, useState } from "react";
import { Routes, Route } from "react-router-dom";
import Navbar from "./components/Navbar";
import TaskBrowser from "./pages/TaskBrowser";
import RunPage from "./pages/RunPage";
import TaskDetail from "./pages/TaskDetail";
import Leaderboard from "./pages/Leaderboard";
import HeadToHead from "./pages/HeadToHead";
import { getModels } from "./api/client";

export default function App() {
  const [mode, setMode] = useState(null);

  useEffect(() => {
    getModels().then((d) => setMode(d.mode)).catch(() => setMode(null));
  }, []);

  return (
    <div className="app">
      <Navbar mode={mode} />
      <div className="container">
        <Routes>
          <Route path="/" element={<TaskBrowser />} />
          <Route path="/tasks/:id/run" element={<RunPage />} />
          <Route path="/tasks/:id" element={<TaskDetail />} />
          <Route path="/leaderboard" element={<Leaderboard />} />
          <Route path="/head-to-head" element={<HeadToHead />} />
        </Routes>
      </div>
    </div>
  );
}
