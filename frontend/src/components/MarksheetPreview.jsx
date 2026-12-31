import { useMemo, useState } from "react";

import { AlertTriangle, ArrowLeft, CheckCircle2, Download, FileSpreadsheet, Send } from "./Icons";


function normalizeVariableName(value) {
  return value.trim().toLowerCase().replace(/\s+/g, " ");
}


function renderTemplate(template, values) {
  return (template || "").replace(/{{\s*([^{}]+?)\s*}}/g, (_, variable) => (
    values[normalizeVariableName(variable)] ?? ""
  ));
}


function statusLabel(status) {
  if (status === "NOT_SENT") return "Ready to send";
  if (status === "DUPLICATE") return "Duplicate";
  if (status === "FAILED") return "Generation failed";
  return "Invalid";
}


function MarksheetDocument({ data, branding }) {
  return (
    <article className="marksheet-document">
      <img className="marksheet-preview-logo" src={branding.logo_uri} alt={branding.institution_name} />
      <h3>{branding.title}</h3>
      <div className="marksheet-student-grid">
        <div><p><strong>Name:</strong> {data.student_name}</p><p><strong>{branding.student_id_label}:</strong> {data.apu_number}</p></div>
        <div><p><strong>Semester:</strong> {data.semester}</p><p><strong>Intake:</strong> {data.intake}</p></div>
      </div>
      <table className="marksheet-preview-table">
        <thead><tr><th>Module Title</th><th>Marks</th></tr></thead>
        <tbody>
          {(data.subjects || []).map((subject) => <tr key={subject.name}><td>{subject.name}</td><td>{subject.mark}</td></tr>)}
          <tr><td><strong>Total</strong></td><td><strong>{data.total}</strong></td></tr>
        </tbody>
      </table>
      <p className="marksheet-result"><strong>Result:</strong> {data.result}</p>
      <div className="marksheet-signature"><img src={branding.signature_uri} alt="Authorized signature" /><div>{branding.signatory}</div></div>
    </article>
  );
}


export default function MarksheetPreview({ preview, sending, error, onBack, onConfirm, onDownloadBulk, downloadingBulk }) {
  const sendableRows = useMemo(() => preview.rows.filter((row) => row.status === "NOT_SENT"), [preview.rows]);
  const initialRow = sendableRows[0] || preview.rows[0];
  const [selectedRowNumber, setSelectedRowNumber] = useState(initialRow?.row_number ?? "");
  const selectedRow = preview.rows.find((row) => row.row_number === Number(selectedRowNumber)) || initialRow;
  const values = selectedRow?.values || {};
  const renderedSubject = renderTemplate(preview.subject, values).replace(/[\r\n]+/g, " ");
  const renderedMessage = renderTemplate(preview.message, values);
  const renderedSignature = renderTemplate(preview.signature, values);
  const body = renderedSignature ? `${renderedMessage}\n\n${renderedSignature}` : renderedMessage;
  const canSend = sendableRows.length > 0;

  return (
    <section className="notice-card preview-card" aria-labelledby="marksheet-preview-heading">
      <div className="section-heading">
        <span className="heading-icon"><FileSpreadsheet aria-hidden="true" /></span>
        <div><p className="eyebrow">Review marksheets</p><h1 id="marksheet-preview-heading">Verify before sending</h1><p>Switch students to inspect the email and attached marksheet generated from each Excel row.</p></div>
      </div>
      {error && <div className="alert alert-error" role="alert">{error}</div>}
      {!canSend && <div className="alert alert-warning">There are no valid unique students to send.</div>}

      <div className="variable-summary">
        <div><strong>Available email variables</strong><p>Use these fields in the subject, message, or signature.</p></div>
        <div className="variable-chips">{preview.available_variables.map((variable) => <code key={variable}>{`{{ ${variable} }}`}</code>)}</div>
      </div>

      <div className="preview-title-row personalized-preview-heading">
        <div><h2>Selected student preview</h2><p>Showing Excel row {selectedRow?.row_number}</p></div>
        {sendableRows.length > 0 && (
          <label className="student-preview-select"><span>Preview student</span><select value={selectedRowNumber} onChange={(event) => setSelectedRowNumber(event.target.value)}>{sendableRows.map((row) => <option key={row.row_number} value={row.row_number}>{row.student_name} ({row.apu_number})</option>)}</select></label>
        )}
      </div>

      <div className="marksheet-preview-grid">
        <div className="preview-section">
          <h2>Email preview</h2>
          <article className="email-preview">
            <dl className="email-headers">
              <div><dt>From</dt><dd>{preview.sender_email}</dd></div><div><dt>To</dt><dd>{selectedRow?.recipient_email || "No valid recipient"}</dd></div><div><dt>Subject</dt><dd>{renderedSubject}</dd></div><div><dt>Attach</dt><dd>{selectedRow?.marksheet_filename}</dd></div>
            </dl>
            <div className="email-body">{body}</div>
          </article>
        </div>
        <div className="preview-section"><h2>PDF marksheet preview</h2><div className="marksheet-document-wrap"><MarksheetDocument branding={preview.branding} data={selectedRow?.marksheet || {}} /></div></div>
      </div>

      <div className="preview-section">
        <div className="preview-title-row recipient-heading">
          <div><h2>Student data verification</h2><p><FileSpreadsheet aria-hidden="true" />{preview.file_name}</p></div>
          <div className="preview-counts"><span className="count-ready"><CheckCircle2 aria-hidden="true" />{preview.sendable_count} ready</span><span className="count-warning"><AlertTriangle aria-hidden="true" />{preview.invalid_count} invalid</span><span className="count-warning">{preview.duplicate_count} duplicate</span></div>
        </div>
        <div className="recipient-table-wrap" tabIndex="0" aria-label="Scrollable marksheet student list">
          <table className="recipient-table personalized-table">
            <thead><tr><th>Row</th><th>{preview.branding.student_id_label}</th><th>Student</th><th>Email</th><th>PDF filename</th><th>Total</th><th>Result</th><th>Verification</th></tr></thead>
            <tbody>{preview.rows.map((row) => <tr key={`${row.row_number}-${row.apu_number}`}><td>{row.row_number}</td><td>{row.apu_number || <em>Blank</em>}</td><td>{row.student_name || <em>Blank</em>}</td><td>{row.recipient_email || <em>Blank</em>}</td><td>{row.marksheet_filename || <em>Not generated</em>}</td><td>{row.marksheet.total}</td><td>{row.marksheet.result}</td><td><span className={`row-status row-status-${row.status.toLowerCase().replace("_", "-")}`}>{statusLabel(row.status)}</span>{row.error_message && <small>{row.error_message}</small>}</td></tr>)}</tbody>
          </table>
        </div>
      </div>

      <div className="confirmation-box"><strong>Prepared {preview.prepared_count} marksheet PDF{preview.prepared_count === 1 ? "" : "s"}.</strong><p>Download the complete ZIP for verification, then send each student only their own PDF.</p></div>
      <div className="review-actions"><button className="button button-secondary" type="button" onClick={onBack} disabled={sending}><ArrowLeft aria-hidden="true" />Back to edit</button><button className="button button-secondary" type="button" onClick={onDownloadBulk} disabled={sending || downloadingBulk || !preview.prepared_count}><Download aria-hidden="true" />{downloadingBulk ? "Preparing ZIP..." : "Download all PDFs"}</button><button className="button button-primary send-button" type="button" onClick={onConfirm} disabled={sending || !canSend}><Send aria-hidden="true" />{sending ? "Sending marksheets..." : "Confirm and Send"}</button></div>
    </section>
  );
}
