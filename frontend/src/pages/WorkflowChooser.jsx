import { FileSpreadsheet, LogOut, Mail } from "../components/Icons";


export default function WorkflowChooser({ user, onChoose, onLogout }) {
  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand-row">
          <span className="small-brand-mark"><Mail aria-hidden="true" /></span>
          <div><strong>College Mail Center</strong><span>Bulk communication tools</span></div>
        </div>
        <div className="staff-row">
          <span>Signed in as <strong>{user.first_name || user.username}</strong></span>
          <button className="button button-quiet" type="button" onClick={onLogout}><LogOut aria-hidden="true" />Logout</button>
        </div>
      </header>
      <div className="content-column workflow-column">
        <section className="notice-card workflow-card">
          <div className="section-heading">
            <span className="heading-icon"><Mail aria-hidden="true" /></span>
            <div>
              <p className="eyebrow">Choose workflow</p>
              <h1>What would you like to send?</h1>
              <p>Notice and marksheet files use separate Excel formats, with the same review and confirmation process.</p>
            </div>
          </div>
          <div className="workflow-grid">
            <button type="button" className="workflow-option" onClick={() => onChoose("notice")}>
              <Mail aria-hidden="true" /><strong>Notice Mail</strong><span>Write a personalized notice using any Excel or CSV columns.</span>
            </button>
            <button type="button" className="workflow-option" onClick={() => onChoose("marksheet")}>
              <FileSpreadsheet aria-hidden="true" /><strong>Marksheet Mail</strong><span>Validate marks, preview each student, and send PDF attachments.</span>
            </button>
          </div>
        </section>
      </div>
    </main>
  );
}
