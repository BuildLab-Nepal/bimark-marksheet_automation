import { useMemo, useState } from "react";

import { AlertTriangle, ArrowLeft, CheckCircle2, FileSpreadsheet, Mail, Send } from "./Icons";


function statusLabel(status) {
  if (status === "NOT_SENT") return "Ready to send";
  if (status === "DUPLICATE") return "Duplicate";
  return "Invalid";
}


function normalizeVariableName(value) {
  return value.trim().toLowerCase().replace(/\s+/g, " ");
}


function renderTemplate(template, values) {
  return (template || "").replace(/{{\s*([^{}]+?)\s*}}/g, (_, variable) => (
    values[normalizeVariableName(variable)] ?? ""
  ));
}


export default function NoticePreview({ preview, sending, error, onBack, onConfirm }) {
  const sendableRows = useMemo(
    () => preview.rows.filter((row) => row.status === "NOT_SENT"),
    [preview.rows],
  );
  const initialRow = sendableRows[0] || preview.rows[0];
  const [selectedRowNumber, setSelectedRowNumber] = useState(initialRow?.row_number ?? "");
  const selectedRow = preview.rows.find((row) => row.row_number === Number(selectedRowNumber)) || initialRow;
  const selectedValues = selectedRow?.values || {};
  const renderedSubject = renderTemplate(preview.subject, selectedValues).replace(/[\r\n]+/g, " ");
  const renderedMessage = renderTemplate(preview.message, selectedValues);
  const renderedSignature = renderTemplate(preview.signature, selectedValues);
  const body = renderedSignature ? `${renderedMessage}\n\n${renderedSignature}` : renderedMessage;
  const canSend = preview.sendable_count > 0;
  const dataColumns = preview.available_variables.filter((column) => column !== "email");

  return (
    <section className="notice-card preview-card" aria-labelledby="preview-heading">
      <div className="section-heading">
        <span className="heading-icon"><Mail aria-hidden="true" /></span>
        <div>
          <p className="eyebrow">Review notice</p>
          <h1 id="preview-heading">Verify before sending</h1>
          <p>Switch students to check exactly how each personalized email will be delivered.</p>
        </div>
      </div>

      {error && <div className="alert alert-error" role="alert">{error}</div>}
      {!canSend && <div className="alert alert-warning">There are no valid unique email addresses to send.</div>}

      <div className="variable-summary">
        <div>
          <strong>Available sheet variables</strong>
          <p>Use these column names inside double curly braces.</p>
        </div>
        <div className="variable-chips">
          {preview.available_variables.map((variable) => <code key={variable}>{`{{ ${variable} }}`}</code>)}
        </div>
        {preview.used_variables.length === 0 && <small>This notice does not currently use personalization variables.</small>}
      </div>

      <div className="preview-section">
        <div className="preview-title-row personalized-preview-heading">
          <div>
            <h2>Personalized email preview</h2>
            <p>Showing Excel row {selectedRow?.row_number}</p>
          </div>
          {sendableRows.length > 0 && (
            <label className="student-preview-select">
              <span>Preview student</span>
              <select value={selectedRowNumber} onChange={(event) => setSelectedRowNumber(event.target.value)}>
                {sendableRows.map((row) => (
                  <option key={row.row_number} value={row.row_number}>
                    Row {row.row_number}: {row.values.name || row.recipient_email}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
        <article className="email-preview">
          <dl className="email-headers">
            <div><dt>From</dt><dd>{preview.sender_email}</dd></div>
            <div><dt>To</dt><dd>{selectedRow?.recipient_email || "No valid recipient"}</dd></div>
            <div><dt>Subject</dt><dd>{renderedSubject}</dd></div>
          </dl>
          <div className="email-body">{body}</div>
        </article>
      </div>

      <div className="preview-section">
        <div className="preview-title-row recipient-heading">
          <div>
            <h2>Student data verification</h2>
            <p><FileSpreadsheet aria-hidden="true" />{preview.file_name}</p>
          </div>
          <div className="preview-counts">
            <span className="count-ready"><CheckCircle2 aria-hidden="true" />{preview.sendable_count} ready</span>
            <span className="count-warning"><AlertTriangle aria-hidden="true" />{preview.invalid_count} invalid</span>
            <span className="count-warning">{preview.duplicate_count} duplicate</span>
          </div>
        </div>

        <div className="recipient-table-wrap" tabIndex="0" aria-label="Scrollable student data list">
          <table className="recipient-table personalized-table">
            <thead>
              <tr>
                <th>Row</th>
                <th>Email</th>
                {dataColumns.map((column) => <th key={column}>{column}</th>)}
                <th>Verification</th>
              </tr>
            </thead>
            <tbody>
              {preview.rows.map((row) => (
                <tr key={`${row.row_number}-${row.recipient_email}`}>
                  <td>{row.row_number}</td>
                  <td>{row.recipient_email || <em>Blank email</em>}</td>
                  {dataColumns.map((column) => <td key={column}>{row.values[column] || <span className="empty-value">Empty</span>}</td>)}
                  <td>
                    <span className={`row-status row-status-${row.status.toLowerCase().replace("_", "-")}`}>
                      {statusLabel(row.status)}
                    </span>
                    {row.error_message && <small>{row.error_message}</small>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="table-help">Only rows marked “Ready to send” receive an email. Empty variable cells become blank text.</p>
      </div>

      <div className="confirmation-box">
        <strong>Ready to send {preview.sendable_count} personalized email{preview.sendable_count === 1 ? "" : "s"}?</strong>
        <p>Each valid student receives values from their own spreadsheet row.</p>
      </div>

      <div className="review-actions">
        <button className="button button-secondary" type="button" onClick={onBack} disabled={sending}>
          <ArrowLeft aria-hidden="true" />Back to edit
        </button>
        <button className="button button-primary send-button" type="button" onClick={onConfirm} disabled={sending || !canSend}>
          <Send aria-hidden="true" />{sending ? "Sending notices..." : "Confirm and Send"}
        </button>
      </div>
    </section>
  );
}
