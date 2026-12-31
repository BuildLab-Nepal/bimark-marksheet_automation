import { useState } from "react";

import { login } from "../api/client";
import { GraduationCap, LockKeyhole, LogIn, UserRound } from "../components/Icons";


export default function LoginPage({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const user = await login(username, password);
      setPassword("");
      onLogin(user);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-shell">
      <section className="login-card" aria-labelledby="login-title">
        <div className="brand-mark"><GraduationCap aria-hidden="true" /></div>
        <p className="eyebrow">School staff portal</p>
        <h1 id="login-title">College Mail Center</h1>
        <p className="intro">Sign in to send personalized notices or generated student marksheets.</p>

        {error && <div className="alert alert-error" role="alert">{error}</div>}

        <form onSubmit={handleSubmit} className="form-stack">
          <label className="field">
            <span>Username</span>
            <span className="input-with-icon">
              <UserRound aria-hidden="true" />
              <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" required />
            </span>
          </label>
          <label className="field">
            <span>Password</span>
            <span className="input-with-icon">
              <LockKeyhole aria-hidden="true" />
              <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" required />
            </span>
          </label>
          <button className="button button-primary" type="submit" disabled={loading}>
            <LogIn aria-hidden="true" />
            {loading ? "Signing in..." : "Login"}
          </button>
        </form>
      </section>
    </main>
  );
}
