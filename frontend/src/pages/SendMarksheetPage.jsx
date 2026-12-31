import { useRef, useState } from "react";

import { downloadFile, downloadLog, previewMarksheets, sendPreparedMarksheets } from "../api/client";
import { ArrowLeft, Download, Eye, FileSpreadsheet, LogOut, RotateCcw } from "../components/Icons";
import MarksheetPreview from "../components/MarksheetPreview";
import ResultSummary from "../components/ResultSummary";


const emptyForm = {
  senderEmail: "",
  appPassword: "",
  subject: "Mid Term Result Marksheet - {{ student name }}",
  message: "Dear {{ student name }},\n\nPlease find attached your Mid Term Result Marksheet for Semester {{ semester }}, Intake {{ intake }}.",
  signature: "Best regards,\nExamination Department",
};


export default function SendMarksheetPage({ user, onLogout, onChangeWorkflow }) {
  const [form, setForm] = useState(emptyForm);
  const [file, setFile] = useState(null);
  const [step, setStep] = useState("compose");
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [previewing, setPreviewing] = useState(false);
  const [sending, setSending] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [downloadingPdfs, setDownloadingPdfs] = useState(false);
  const fileInputRef = useRef(null);

  function updateField(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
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
    if (!file) {
      setError("Choose the marksheet Excel .xlsx file before continuing.");
      return;
    }
    setPreviewing(true);
    try {
      setPreview(await previewMarksheets(buildPayload(false)));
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
      setResult(await sendPreparedMarksheets(preview.batch_id, form.appPassword));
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

  async function handleDownloadDemo() {
    setError("");
    try {
      await downloadFile("/api/marksheets/demo/", "marksheet-demo.xlsx");
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  async function handleDownloadPdfs(url = preview?.bulk_download_url) {
    if (!url) return;
    setError("");
    setDownloadingPdfs(true);
    try {
      await downloadFile(url, `marksheet-batch-${preview?.batch_id || result?.id}-pdfs.zip`);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setDownloadingPdfs(false);
    }
  }

  async function handleDownload() {
    setError("");
    setDownloading(true);
    try {
      await downloadLog(result.download_url, result.id, "marksheet");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setDownloading(false);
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
        <div className="brand-row"><span className="small-brand-mark"><FileSpreadsheet aria-hidden="true" /></span><div><strong>Marksheet Mail</strong><span>PDF generation and bulk delivery</span></div></div>
        <div className="staff-row"><button className="button button-quiet" type="button" onClick={onChangeWorkflow}><ArrowLeft aria-hidden="true" />Workflows</button><span>Signed in as <strong>{user.first_name || user.username}</strong></span><button className="button button-quiet" type="button" onClick={onLogout}><LogOut aria-hidden="true" />Logout</button></div>
      </header>
      <div className="content-column marksheet-content-column">
        <nav className="step-indicator" aria-label="Marksheet sending progress"><span className={step === "compose" ? "active" : "complete"}>1. Prepare</span><span className={step === "review" ? "active" : step === "result" ? "complete" : ""}>2. Review</span><span className={step === "result" ? "active" : ""}>3. Result</span></nav>

        {step === "compose" && (
          <section className="notice-card">
            <div className="section-heading"><span className="heading-icon"><FileSpreadsheet aria-hidden="true" /></span><div><p className="eyebrow">New marksheet batch</p><h1>Generate and email student marksheets</h1><p>Upload the dedicated Marks workbook, then preview every email and PDF before sending.</p></div></div>
            {error && <div className="alert alert-error" role="alert">{error}</div>}
            <form onSubmit={handlePreview} className="notice-form">
              <div className="two-column">
                <label className="field"><span>Sender email</span><input type="email" name="senderEmail" value={form.senderEmail} onChange={updateField} disabled={previewing} required /><small>Use the Gmail account connected to the App Password.</small></label>
                <label className="field"><span>Gmail App Password</span><input type="password" name="appPassword" value={form.appPassword} onChange={updateField} disabled={previewing} autoComplete="off" required /><small>Used only after final confirmation and never stored.</small></label>
              </div>
              <label className="field"><span>Email subject</span><input name="subject" value={form.subject} onChange={updateField} disabled={previewing} maxLength={255} required /><small>Use marksheet variables such as {`{{ student name }}`} or {`{{ calculated result }}`}.</small></label>
              <label className="field"><span>Email message</span><textarea name="message" rows="7" value={form.message} onChange={updateField} disabled={previewing} required /></label>
              <label className="field"><span>Signature / Regards <em>Optional</em></span><textarea name="signature" rows="3" value={form.signature} onChange={updateField} disabled={previewing} /></label>
              <div className="field"><span>Dedicated marksheet workbook</span><button className={`upload-box ${file ? "has-file" : ""}`} type="button" onClick={() => fileInputRef.current?.click()} disabled={previewing}><FileSpreadsheet aria-hidden="true" /><strong>{file ? file.name : "Choose Marks Excel file"}</strong><small>Requires an .xlsx workbook with a sheet named Marks and the marksheet-specific columns.</small></button><input ref={fileInputRef} className="visually-hidden" type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" onChange={(event) => setFile(event.target.files?.[0] || null)} /><button className="button button-secondary demo-download" type="button" onClick={handleDownloadDemo} disabled={previewing}><Download aria-hidden="true" />Download demo marksheet Excel</button></div>
              <div className="form-actions"><p>No PDF is emailed during preview.</p><button className="button button-primary send-button" type="submit" disabled={previewing}><Eye aria-hidden="true" />{previewing ? "Preparing previews..." : "Next: Review Marksheets"}</button></div>
            </form>
          </section>
        )}

        {step === "review" && preview && <MarksheetPreview preview={preview} sending={sending} error={error} onBack={() => { setError(""); setStep("compose"); }} onConfirm={handleConfirmSend} onDownloadBulk={() => handleDownloadPdfs()} downloadingBulk={downloadingPdfs} />}
        {step === "result" && result && <>{error && <div className="alert alert-error">{error}</div>}<ResultSummary result={result} onDownload={handleDownload} downloading={downloading} />{result.bulk_download_url && <button className="button button-secondary" type="button" onClick={() => handleDownloadPdfs(result.bulk_download_url)} disabled={downloadingPdfs}><Download aria-hidden="true" />{downloadingPdfs ? "Preparing ZIP..." : "Download all marksheet PDFs"}</button>}<div className="result-actions"><button className="button button-secondary" type="button" onClick={handleStartNew}><RotateCcw aria-hidden="true" />Prepare another marksheet batch</button><p>Download the delivery log, PDF ZIP, or begin another batch.</p></div></>}
      </div>
    </main>
  );
}
