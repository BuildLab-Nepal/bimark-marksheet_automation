const TOKEN_KEY = "notice_mail_token";


export function getToken() {
  return sessionStorage.getItem(TOKEN_KEY);
}


export function setToken(token) {
  sessionStorage.setItem(TOKEN_KEY, token);
}


export function clearToken() {
  sessionStorage.removeItem(TOKEN_KEY);
}


async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {});
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Token ${token}`);
  }
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(path, { ...options, headers });
  const contentType = response.headers.get("content-type") || "";
  const body = contentType.includes("application/json") ? await response.json() : null;

  // For batch sending endpoints, check the batch status even on 200 responses
  if (path.includes("/send") && body?.status) {
    if (body.status === "FAILED" && !response.ok) {
      // Already an error status code, will be handled below
    } else if (body.status === "FAILED") {
      // Return with 500-like error even though response says 200
      const error = new Error(body?.error_message || "Email sending failed completely.");
      error.status = 500;
      error.data = body;
      throw error;
    } else if (body.status === "PARTIAL") {
      // Return with 206-like error for partial failures
      const error = new Error(body?.error_message || `Some emails failed (${body.failed_count} failed, ${body.sent_count} sent).`);
      error.status = 206;
      error.data = body;
      throw error;
    }
  }

  if (!response.ok) {
    // For send endpoints, prefer error_message from batch response
    const errorMessage = body?.error_message || body?.detail || (
      response.status >= 500
        ? "The server could not complete the request. Check the backend console for the recorded error."
        : "The request could not be completed."
    );
    const error = new Error(errorMessage);
    error.status = response.status;
    error.data = body;
    throw error;
  }
  return body;
}


export async function login(username, password) {
  const data = await apiRequest("/api/auth/login/", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  setToken(data.token);
  return data.user;
}


export async function getCurrentUser() {
  const data = await apiRequest("/api/auth/me/");
  return data.user;
}


export async function logout() {
  try {
    await apiRequest("/api/auth/logout/", { method: "POST" });
  } finally {
    clearToken();
  }
}


export function sendNotice(formData) {
  return apiRequest("/api/notices/send/", { method: "POST", body: formData });
}


export function previewNotice(formData) {
  return apiRequest("/api/notices/preview/", { method: "POST", body: formData });
}


export function sendMarksheets(formData) {
  return apiRequest("/api/marksheets/send/", { method: "POST", body: formData });
}


export function previewMarksheets(formData) {
  return apiRequest("/api/marksheets/prepare/", { method: "POST", body: formData });
}


export function sendPreparedMarksheets(batchId, appPassword) {
  return apiRequest("/api/marksheets/send-prepared/", {
    method: "POST",
    body: JSON.stringify({ batch_id: batchId, app_password: appPassword }),
  });
}


export async function downloadLog(downloadUrl, batchId, prefix = "notice") {
  return downloadFile(downloadUrl, `${prefix}-batch-${batchId}-log.csv`);
}


export async function downloadFile(downloadUrl, fallbackName) {
  const headers = new Headers();
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Token ${token}`);
  }
  const response = await fetch(downloadUrl, { headers });
  if (!response.ok) {
    const contentType = response.headers.get("content-type") || "";
    const body = contentType.includes("application/json") ? await response.json() : null;
    throw new Error(body?.detail || "The file could not be downloaded.");
  }
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = objectUrl;
  const disposition = response.headers.get("content-disposition") || "";
  const match = disposition.match(/filename="?([^";]+)"?/i);
  anchor.download = match?.[1] || fallbackName;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(objectUrl);
}
