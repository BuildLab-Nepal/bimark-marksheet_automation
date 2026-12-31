import { AlertTriangle, CheckCircle2, Download, MailX, Users, XCircle } from "./Icons";


const metrics = [
  ["Total", "total_count", Users, "neutral"],
  ["Sent", "sent_count", CheckCircle2, "success"],
  ["Failed", "failed_count", XCircle, "danger"],
  ["Invalid", "invalid_count", MailX, "warning"],
  ["Duplicate", "duplicate_count", AlertTriangle, "warning"],
];


export default function ResultSummary({ result, onDownload, downloading }) {
  if (!result) {
    return null;
  }

  const tone = result.status === "COMPLETED" ? "success" : result.status === "PARTIAL" ? "warning" : "danger";
  return (
    <section className="result-card" aria-labelledby="result-heading">
      <div className="result-heading-row">
        <div>
          <p className="eyebrow">Batch #{result.id}</p>
          <h2 id="result-heading">Sending result</h2>
        </div>
        <span className={`status-pill status-${tone}`}>{result.status.replace("_", " ")}</span>
      </div>

      {result.error_message && <div className={`alert alert-${tone}`}>{result.error_message}</div>}

      <div className="metric-grid">
        {metrics.map(([label, key, Icon, metricTone]) => (
          <div className={`metric metric-${metricTone}`} key={key}>
            <Icon aria-hidden="true" />
            <strong>{result[key] ?? 0}</strong>
            <span>{label}</span>
          </div>
        ))}
      </div>

      <button className="button button-secondary" type="button" onClick={onDownload} disabled={downloading}>
        <Download aria-hidden="true" />
        {downloading ? "Downloading..." : "Download sending log"}
      </button>
    </section>
  );
}
