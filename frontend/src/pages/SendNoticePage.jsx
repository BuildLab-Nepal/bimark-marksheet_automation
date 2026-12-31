import { useRef, useState } from "react";

import { downloadFile, downloadLog, previewNotice, sendNotice } from "../api/client";
import { ArrowLeft, Download, Eye, FileSpreadsheet, GraduationCap, LogOut, Mail, RotateCcw } from "../components/Icons";
import NoticePreview from "../components/NoticePreview";
import ResultSummary from "../components/ResultSummary";


const emptyForm = {
  senderEmail: "",
  appPassword: "",
  subject: "",
  message: "",
  signature: "",
};


export default function SendNoticePage({ user, onLogout, onChangeWorkflow }) {
  const [form, setForm] = useState(emptyForm);
  const [file, setFile] = useState(null);
  const [step, setStep] = useState("compose");
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [previewing, setPreviewing] = useState(false);
  const [sending, setSending] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const fileInputRef = useRef(null);

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  function buildPayload(includePassword) {
    const payload = new FormData();
    payload.append("sender_email", form.senderEmail);
    if (includePassword) payload.append("app_password", form.appPassword);
    payload.append("subject", form.subject);
    payload.append("message", form.message);
    payload.append("signature", form.signature);
    payload.append("file", file);
    return payload;
  }

  async function handlePreview(event) {
    event.preventDefault();
    setError("");
    setResult(null);
    if (!file) {
      setError("Choose an Excel .xlsx or CSV file before continuing.");
      return;
    }

    setPreviewing(true);
    try {
      const response = await previewNotice(buildPayload(false));
      setPreview(response);
      setStep("review");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setPreviewing(false);
    }
  }

  async function handleConfirmSend() {
    setError("");
    setSending(true);
    try {
      const response = await sendNotice(buildPayload(true));
      setResult(response);
      setStep("result");
    } catch (requestError) {
      if (requestError.data?.id) {
        setResult(requestError.data);
        setStep("result");
      } else {
        setStep("compose");
      }
      setError(requestError.message);
    } finally {
      setForm((current) => ({ ...current, appPassword: "" }));
      setSending(false);
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  async function handleDownload() {
    setError("");
    setDownloading(true);
    try {
      await downloadLog(result.download_url, result.id);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setDownloading(false);
    }
  }

  async function handleDownloadDemo() {
    setError("");
    try {
      await downloadFile("/api/notices/demo/", "notice-recipients-demo.xlsx");
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  function handleStartNew() {
    setForm(emptyForm);
    setFile(null);
    setPreview(null);
    setResult(null);
    setError("");
    setStep("compose");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand-row">
          <span className="small-brand-mark"><GraduationCap aria-hidden="true" /></span>
          <div><strong>Notice Mail</strong><span>School staff</span></div>
        </div>
        <div className="staff-row">
          <button className="button button-quiet" type="button" onClick={onChangeWorkflow}><ArrowLeft aria-hidden="true" />Workflows</button>
          <span>Signed in as <strong>{user.first_name || user.username}</strong></span>
          <button className="button button-quiet" type="button" onClick={onLogout}><LogOut aria-hidden="true" />Logout</button>
        </div>
      </header>

      <div className="content-column">
        <nav className="step-indicator" aria-label="Notice sending progress">
          <span className={step === "compose" ? "active" : "complete"}>1. Compose</span>
          <span className={step === "review" ? "active" : step === "result" ? "complete" : ""}>2. Review</span>
          <span className={step === "result" ? "active" : ""}>3. Result</span>
        </nav>

        {step === "compose" && (
          <section className="notice-card" aria-labelledby="notice-heading">
            <div className="section-heading">
              <span className="heading-icon"><Mail aria-hidden="true" /></span>
              <div>
                <p className="eyebrow">New notice</p>
                <h1 id="notice-heading">Prepare notice for students</h1>
                <p>You will review the message and student list before anything is sent.</p>
              </div>
            </div>

            {error && <div className="alert alert-error" role="alert">{error}</div>}

            <form onSubmit={handlePreview} className="notice-form">
              <div className="two-column">
                <label className="field">
                  <span>Sender email</span>
                  <input type="email" name="senderEmail" placeholder="school.notice@example.com" value={form.senderEmail} onChange={updateField} disabled={previewing} required />
                  <small>Use the email account connected to your Gmail App Password.</small>
                </label>
                <label className="field">
                  <span>Gmail App Password</span>
                  <input type="password" name="appPassword" value={form.appPassword} onChange={updateField} disabled={previewing} autoComplete="off" required />
                  <small>Used only after final confirmation. It is never shown in preview or saved.</small>
                </label>
              </div>

              <label className="field">
                <span>Subject</span>
                <input name="subject" placeholder="Example: School closed on Friday" value={form.subject} onChange={updateField} disabled={previewing} maxLength={255} required />
                <small>You may personalize it, for example: Result notice for {`{{ name }}`}.</small>
              </label>

              <label className="field">
                <span>Message content</span>
                <textarea name="message" rows="7" placeholder="Write the notice in clear, simple language..." value={form.message} onChange={updateField} disabled={previewing} required />
                <small>Use a sheet column inside curly braces, such as {`{{ name }}`} or {`{{ math marks }}`}.</small>
              </label>

              <label className="field">
                <span>Signature / Regards <em>Optional</em></span>
                <textarea name="signature" rows="3" placeholder={'Regards,\nSchool Administration'} value={form.signature} onChange={updateField} disabled={previewing} />
              </label>

              <div className="field">
                <span>Student recipient file</span>
                <button className={`upload-box ${file ? "has-file" : ""}`} type="button" onClick={() => fileInputRef.current?.click()} disabled={previewing}>
                  <FileSpreadsheet aria-hidden="true" />
                  <strong>{file ? file.name : "Choose Excel or CSV file"}</strong>
                  <small>Every column becomes a personalization variable. An email column is required. Maximum 500 rows and 5 MB.</small>
                </button>
                <input ref={fileInputRef} className="visually-hidden" type="file" accept=".xlsx,.csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv" onChange={(event) => setFile(event.target.files?.[0] || null)} />
                <button className="button button-secondary demo-download" type="button" onClick={handleDownloadDemo} disabled={previewing}><Download aria-hidden="true" />Download demo recipient Excel</button>
              </div>

              <div className="form-actions">
                <p>No email is sent during the next preview step.</p>
                <button className="button button-primary send-button" type="submit" disabled={previewing}>
                  <Eye aria-hidden="true" />{previewing ? "Preparing preview..." : "Next: Review Notice"}
                </button>
              </div>
            </form>
          </section>
        )}

        {step === "review" && preview && (
          <NoticePreview
            preview={preview}
            sending={sending}
            error={error}
            onBack={() => { setError(""); setStep("compose"); }}
            onConfirm={handleConfirmSend}
          />
        )}

        {step === "result" && result && (
          <>
            {error && <div className="alert alert-error" role="alert">{error}</div>}
            <ResultSummary result={result} onDownload={handleDownload} downloading={downloading} />
            <div className="result-actions">
              <button className="button button-secondary" type="button" onClick={handleStartNew}>
                <RotateCcw aria-hidden="true" />Prepare another notice
              </button>
              <p>You can download the log above, prepare another notice, or log out.</p>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
