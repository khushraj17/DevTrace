
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ingestRepository } from "../services/api";
import "./Home.css";

function Home() {
  const navigate = useNavigate();

  const [repoUrl, setRepoUrl] = useState("");
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async (e) => {
    e.preventDefault();

    setError("");
    setStatus("");

    const githubPattern =
      /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/?$/;

    const trimmedUrl = repoUrl.trim();

    if (!githubPattern.test(trimmedUrl)) {
      setError("Enter a valid public GitHub repository URL.");
      return;
    }

    try {
      setLoading(true);
      setStatus("Cloning and analyzing repository...");

      const result = await ingestRepository(trimmedUrl);

      if (!result.repository_id) {
        throw new Error("Repository ID was not returned by the server.");
      }

      if (result.status !== "completed") {
        throw new Error(
          `Repository indexing did not complete. Status: ${result.status}`
        );
      }

      navigate("/chat", {
        state: {
          repositoryId: result.repository_id,
          owner: result.owner,
          name: result.name,
        },
      });

    } catch (err) {
      setError(err.message || "Something went wrong.");
      setStatus("");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="home-page">
      <section className="hero-section">
        <span className="hero-label">
          AI-POWERED CODEBASE INTELLIGENCE
        </span>

        <h1>
          Understand your codebase.
          <br />
          <span>Trace every question.</span>
        </h1>

        <p className="hero-description">
          Connect any GitHub repository and explore its architecture,
          understand implementations, and ask questions about your code.
        </p>

        <form className="repo-form" onSubmit={handleAnalyze}>
          <label htmlFor="repo-url">
            GitHub Repository URL
          </label>

          <div className="repo-input-wrapper">
            <span className="repo-prefix">GH</span>

            <input
              id="repo-url"
              type="url"
              placeholder="https://github.com/username/repository"
              value={repoUrl}
              disabled={loading}
              onChange={(e) => {
                setRepoUrl(e.target.value);
                setError("");
                setStatus("");
              }}
            />

            <button
              type="submit"
              disabled={!repoUrl.trim() || loading}
            >
              {loading ? "Analyzing..." : "Analyze Repository"}
              {!loading && <span aria-hidden="true"> →</span>}
            </button>
          </div>

          {error && (
            <p className="form-error">{error}</p>
          )}

          {status && (
            <p className="form-status">{status}</p>
          )}

          <p className="form-hint">
            Currently designed for public GitHub repositories.
          </p>
        </form>
      </section>

      <section className="features-section">
        <div className="section-heading">
          <span>WHAT YOU CAN DO</span>
          <h2>Explore your code, differently.</h2>
        </div>

        <div className="features-grid">
          <article className="feature-card">
            <span className="feature-number">01</span>
            <h3>Architecture</h3>
            <p>
              Understand repository structure, modules, classes,
              and their relationships.
            </p>
          </article>

          <article className="feature-card">
            <span className="feature-number">02</span>
            <h3>Code Intelligence</h3>
            <p>
              Find relevant functions and trace where important
              implementations live.
            </p>
          </article>

          <article className="feature-card">
            <span className="feature-number">03</span>
            <h3>Ask AI</h3>
            <p>
              Ask questions about your codebase and receive
              evidence-backed answers.
            </p>
          </article>
        </div>
      </section>
    </main>
  );
}

export default Home;
