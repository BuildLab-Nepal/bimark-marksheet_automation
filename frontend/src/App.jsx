import { useEffect, useState } from "react";

import { clearToken, getCurrentUser, getToken, logout } from "./api/client";
import LoginPage from "./pages/LoginPage";
import SendMarksheetPage from "./pages/SendMarksheetPage";
import SendNoticePage from "./pages/SendNoticePage";
import WorkflowChooser from "./pages/WorkflowChooser";


export default function App() {
  const [user, setUser] = useState(null);
  const [checkingSession, setCheckingSession] = useState(Boolean(getToken()));
  const [workflow, setWorkflow] = useState(null);

  useEffect(() => {
    if (!getToken()) {
      return;
    }
    getCurrentUser()
      .then(setUser)
      .catch(clearToken)
      .finally(() => setCheckingSession(false));
  }, []);

  async function handleLogout() {
    await logout();
    setUser(null);
    setWorkflow(null);
  }

  if (checkingSession) {
    return <div className="page-state">Checking your staff session...</div>;
  }
  if (!user) {
    return <LoginPage onLogin={setUser} />;
  }
  if (!workflow) {
    return <WorkflowChooser user={user} onChoose={setWorkflow} onLogout={handleLogout} />;
  }
  if (workflow === "marksheet") {
    return <SendMarksheetPage user={user} onLogout={handleLogout} onChangeWorkflow={() => setWorkflow(null)} />;
  }
  return <SendNoticePage user={user} onLogout={handleLogout} onChangeWorkflow={() => setWorkflow(null)} />;
}
