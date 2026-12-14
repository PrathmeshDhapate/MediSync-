
import { useState } from "react";
import axios from "axios";
import {
  Activity,
  Search,
  BookOpen,
  FileText,
  ShieldCheck,
  Database,
  ChevronDown,
  ChevronRight,
  ArrowUp,
  Sparkles,
  Microscope,
  CheckCircle2,
  AlertCircle,
  Copy,
  ExternalLink,
  Menu,
  X,
  Layers3,
  FlaskConical,
} from "lucide-react";
import "./App.css";

const API_URL = "http://localhost:8000/api/v1/research/ask";

type Claim = {
  claim: string;
  citation_ids: string[];
};

type Citation = {
  citation_id: string;
  paper_id: number;
  chunk_id: number;
  paper_title: string;
};

type CitationValidation = {
  used_citations: string[];
  invalid_citations: string[];
  is_valid: boolean;
};

type ClaimValidationResult = {
  claim_id: number;
  verdict: string;
  reason: string;
};

type ClaimValidation = {
  results: ClaimValidationResult[];
};

type RetrievedChunk = [
  {
    id: number;
    chunk_index: number;
    content: string;
    created_at: string;
    paper_id: number;
    parent_chunk_id: number | null;
    section_name: string;
    token_count: number;
    embedding: number[] | null;
  },
  string,
  number,
  number
];

type ResearchResponse = {
  answer: string;
  claims: Claim[];
  citations: Citation[];
  citation_validation: CitationValidation;
  claim_validation: ClaimValidation;
  retrieved_chunks: RetrievedChunk[];
};

function App() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<ResearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [expandedChunks, setExpandedChunks] = useState<number[]>([]);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const askQuestion = async () => {
    if (question.trim().length < 3 || loading) return;

    setLoading(true);
    setError("");
    setResult(null);
    setExpandedChunks([]);

    try {
      const response = await axios.post(API_URL, {
        question: question.trim(),
        paper_id: null,
      });

      setResult(response.data);
    } catch (err: unknown) {
      if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;

    setError(
      typeof detail === "string"
        ? detail
        : err.message || "Unable to connect to MediSync."
    );
  } else if (err instanceof Error) {
    setError(err.message);
  } else {
    setError("An unexpected error occurred.");
  }
    } finally {
      setLoading(false);
    }
  };

  const toggleChunk = (index: number) => {
    setExpandedChunks((previous) =>
      previous.includes(index)
        ? previous.filter((item) => item !== index)
        : [...previous, index]
    );
  };

  const copyAnswer = async () => {
    if (result?.answer) {
      await navigator.clipboard.writeText(result.answer);
    }
  };

  const citationIsValid =
    result?.citation_validation?.is_valid;

  const getChunk = (item: RetrievedChunk) => {
  const [chunk, title] = item;

  return { chunk, title };
};

  const getClaimText = (claim: Claim): string => {
  return claim.claim;
};

  const formatValue = (value: unknown): string => {
  if (value === null || value === undefined) {
    return "Not available";
  }

  if (typeof value === "string") {
    return value;
  }

  return JSON.stringify(value, null, 2);
};

  return (
    <div className="app-shell">
      {/* SIDEBAR */}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-icon">
            <Activity size={23} />
          </div>
          <div>
            <h2>MediSync</h2>
            <span>MEDICAL INTELLIGENCE</span>
          </div>
          <button
            className="mobile-close"
            onClick={() => setSidebarOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav className="sidebar-nav">
          <button className="nav-item active">
            <Search size={19} />
            <span>Research Assistant</span>
          </button>
          <button className="nav-item" disabled>
            <BookOpen size={19} />
            <span>Research History</span>
            <span className="coming-soon">Soon</span>
          </button>
          <button className="nav-item" disabled>
            <Database size={19} />
            <span>Knowledge Base</span>
            <span className="coming-soon">Soon</span>
          </button>
        </nav>

        <div className="sidebar-divider" />

        <div className="workspace-label">RESEARCH MODE</div>

        <div className="corpus-card">
          <div className="corpus-icon">
            <Layers3 size={18} />
          </div>
          <div>
            <strong>Global Corpus</strong>
            <span>All available research papers</span>
          </div>
          <CheckCircle2 size={16} className="corpus-check" />
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className="status-dot" />
            <span>Research system</span>
            <strong>Ready</strong>
          </div>
          <div className="sidebar-footer">
            <div className="footer-logo">
              <Microscope size={19} />
            </div>
            <div>
              <strong>MediSync AI</strong>
              <span>Evidence-based research</span>
            </div>
          </div>
        </div>
      </aside>

      {sidebarOpen && (
        <div
          className="sidebar-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* MAIN CONTENT */}
      <main className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={21} />
            </button>
            <div className="breadcrumb">
              <span>Workspace</span>
              <ChevronRight size={15} />
              <strong>Research Assistant</strong>
            </div>
          </div>

          <div className="topbar-right">
            <span className="environment-tag">
              <span className="status-dot" />
              AI Research Environment
            </span>
            <div className="profile-avatar">M</div>
          </div>
        </header>

        <div className="content-wrapper">
          {/* HERO / SEARCH */}
          <section className="hero-section">
            <div className="hero-eyebrow">
              <Sparkles size={15} />
              <span>AI-POWERED MEDICAL RESEARCH</span>
            </div>

            <h1>
              Explore medical research.
              <br />
              <span>Discover scientific evidence.</span>
            </h1>

            <p className="hero-description">
              Ask complex medical questions and get evidence-grounded
              answers from scientific literature.
            </p>

            <div className="search-panel">
              <div className="search-label">
                <FlaskConical size={17} />
                <span>YOUR RESEARCH QUESTION</span>
              </div>

              <textarea
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    askQuestion();
                  }
                }}
                placeholder="Example: What is the role of TREM2 in Alzheimer's disease?"
                rows={3}
                maxLength={1000}
                disabled={loading}
              />

              <div className="search-bottom">
                <div className="search-hint">
                  <span className="corpus-pill">
                    <Database size={13} />
                    Global Corpus
                  </span>
                  <span>Press Enter to research</span>
                </div>

                <button
                  className="search-button"
                  onClick={askQuestion}
                  disabled={loading || question.trim().length < 3}
                >
                  {loading ? (
                    <>
                      <span className="spinner" />
                      Researching...
                    </>
                  ) : (
                    <>
                      Research
                      <ArrowUp size={17} />
                    </>
                  )}
                </button>
              </div>
            </div>

            {!result && !loading && !error && (
              <div className="suggestion-text">
                <span>Try asking:</span>
                <button
                  onClick={() =>
                    setQuestion(
                      "What is the role of TREM2 in Alzheimer's disease?"
                    )
                  }
                >
                  TREM2 and Alzheimer's disease
                </button>
                <button
                  onClick={() =>
                    setQuestion(
                      "What are the molecular mechanisms involved in diabetes?"
                    )
                  }
                >
                  Molecular mechanisms of diabetes
                </button>
              </div>
            )}
          </section>

          {/* LOADING */}
          {loading && (
            <section className="loading-panel">
              <div className="loading-icon">
                <Activity size={25} />
              </div>
              <h3>Analyzing scientific literature</h3>
              <p>
                Retrieving relevant evidence, generating an answer and
                validating scientific claims.
              </p>
              <div className="loading-track">
                <div className="loading-progress" />
              </div>
              <span className="loading-caption">
                Please wait while MediSync processes your question.
              </span>
            </section>
          )}

          {/* ERROR */}
          {error && (
            <div className="error-panel">
              <AlertCircle size={21} />
              <div>
                <strong>Research request failed</strong>
                <p>{error}</p>
                <span>
                  Check that your FastAPI backend is running and accessible.
                </span>
              </div>
            </div>
          )}

          {/* RESULTS */}
          {result && (
            <section className="results-section">
              <div className="results-heading">
                <div>
                  <div className="section-eyebrow">RESEARCH OUTPUT</div>
                  <h2>Research Results</h2>
                  <p>Your evidence-grounded research report is ready.</p>
                </div>
                <button
                  className="new-search-button"
                  onClick={() => {
                    setResult(null);
                    setQuestion("");
                    setError("");
                  }}
                >
                  <Search size={16} />
                  New research
                </button>
              </div>

              {/* SUMMARY METRICS */}
              <div className="metrics-grid">
                <div className="metric-card">
                  <div className="metric-icon blue">
                    <FileText size={19} />
                  </div>
                  <div>
                    <span>Scientific claims</span>
                    <strong>{result.claims?.length ?? 0}</strong>
                  </div>
                </div>

                <div className="metric-card">
                  <div className="metric-icon purple">
                    <BookOpen size={19} />
                  </div>
                  <div>
                    <span>Source citations</span>
                    <strong>{result.citations?.length ?? 0}</strong>
                  </div>
                </div>

                <div className="metric-card">
                  <div className="metric-icon green">
                    <Database size={19} />
                  </div>
                  <div>
                    <span>Retrieved evidence</span>
                    <strong>{result.retrieved_chunks?.length ?? 0}</strong>
                  </div>
                </div>

                <div className="metric-card">
                  <div className="metric-icon orange">
                    <ShieldCheck size={19} />
                  </div>
                  <div>
                    <span>Citation references</span>
                    <strong>
                      {citationIsValid === undefined
                        ? "—"
                        : citationIsValid
                          ? "Valid"
                          : "Review"}
                    </strong>
                  </div>
                </div>
              </div>

              {/* ANSWER */}
              <div className="result-card answer-card">
                <div className="card-heading">
                  <div className="heading-icon answer-heading-icon">
                    <Sparkles size={19} />
                  </div>
                  <div>
                    <h3>AI Research Answer</h3>
                    <span>Generated from retrieved scientific evidence</span>
                  </div>
                  <button
                    className="icon-button copy-button"
                    onClick={copyAnswer}
                    title="Copy answer"
                  >
                    <Copy size={17} />
                  </button>
                </div>

                <div className="answer-content">
                  {result.answer || "No answer was generated."}
                </div>
                <div className="answer-footer">
                  <ShieldCheck size={15} />
                  Evidence-grounded response
                </div>
              </div>

              {/* VALIDATION */}
              <div className="validation-grid">
                <div className="result-card validation-card">
                  <div className="card-heading">
                    <div className="heading-icon green-heading-icon">
                      <CheckCircle2 size={19} />
                    </div>
                    <div>
                      <h3>Citation Validation</h3>
                      <span>Reference integrity check</span>
                    </div>
                  </div>

                  <div className="validation-status">
                    {citationIsValid === true ? (
                      <span className="status-success">
                        <CheckCircle2 size={16} /> Valid citations
                      </span>
                    ) : citationIsValid === false ? (
                      <span className="status-danger">
                        <AlertCircle size={16} /> Invalid references found
                      </span>
                    ) : (
                      <span className="status-neutral">
                        Not available
                      </span>
                    )}
                  </div>

                  <div className="validation-detail">
                    <span>Used citations</span>
                    <strong>
                      {result.citation_validation?.used_citations?.length ?? 0}
                    </strong>
                  </div>
                  <div className="validation-detail">
                    <span>Invalid citations</span>
                    <strong>
                      {result.citation_validation?.invalid_citations?.length ?? 0}
                    </strong>
                  </div>

                  {result.citation_validation?.invalid_citations?.length > 0 && (
                    <div className="invalid-list">
                      {result.citation_validation.invalid_citations.join(", ")}
                    </div>
                  )}
                </div>

                <div className="result-card validation-card">
                  <div className="card-heading">
                    <div className="heading-icon purple-heading-icon">
                      <ShieldCheck size={19} />
                    </div>
                    <div>
                      <h3>Claim Validation</h3>
                      <span>Scientific evidence verification</span>
                    </div>
                  </div>

                  <pre className="validation-json">
                    {formatValue(result.claim_validation)}
                  </pre>
                </div>
              </div>

              {/* CLAIMS */}
              <div className="result-card">
                <div className="card-heading">
                  <div className="heading-icon blue-heading-icon">
                    <FlaskConical size={19} />
                  </div>
                  <div>
                    <h3>Scientific Claims</h3>
                    <span>
                      {result.claims?.length ?? 0} claims from the generated answer
                    </span>
                  </div>
                </div>

                {result.claims?.length ? (
                  <div className="claims-list">
                    {result.claims.map((claim, index) => (
                      <div className="claim-item" key={index}>
                        <div className="claim-number">
                          {String(index + 1).padStart(2, "0")}
                        </div>
                        <div className="claim-body">
                          <strong>Scientific Claim {index + 1}</strong>
                          <p>{getClaimText(claim)}</p>
                          {claim?.citation_ids && (
                            <div className="claim-citations">
                              {claim.citation_ids.map((id: string) => (
                                <span key={id}>[{id}]</span>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="empty-message">No individual claims available.</p>
                )}
              </div>

              {/* CITATIONS */}
              <div className="result-card">
                <div className="card-heading">
                  <div className="heading-icon purple-heading-icon">
                    <BookOpen size={19} />
                  </div>
                  <div>
                    <h3>Research Sources</h3>
                    <span>Scientific papers referenced in the answer</span>
                  </div>
                </div>

                {result.citations?.length ? (
                  <div className="citations-list">
                    {result.citations.map((citation, index) => (
                      <div className="citation-item" key={index}>
                        <div className="citation-badge">
                          [{citation.citation_id || `S${index + 1}`}]
                        </div>
                        <div className="citation-info">
                          <strong>
                            {citation.paper_title || "Research paper"}
                          </strong>
                          <span>
                            Paper ID: {citation.paper_id ?? "—"} · Chunk ID:{" "}
                            {citation.chunk_id ?? "—"}
                          </span>
                        </div>
                        <button
                          className="icon-button"
                          title="View source evidence"
                          onClick={() => {
                            document
                              .getElementById(`evidence-${index}`)
                              ?.scrollIntoView({ behavior: "smooth" });
                          }}
                        >
                          <ExternalLink size={17} />
                        </button>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="empty-message">No citations available.</p>
                )}
              </div>

              {/* EVIDENCE */}
              <div className="result-card">
                <div className="card-heading">
                  <div className="heading-icon orange-heading-icon">
                    <Database size={19} />
                  </div>
                  <div>
                    <h3>Retrieved Scientific Evidence</h3>
                    <span>
                      Original research chunks retrieved by the hybrid search
                    </span>
                  </div>
                </div>

                {result.retrieved_chunks?.length ? (
                  <div className="evidence-list">
                    {result.retrieved_chunks.map((item, index) => {
                      const { chunk, title } = getChunk(item);
                      const expanded = expandedChunks.includes(index);

                      return (
                        <div
                          className="evidence-item"
                          id={`evidence-${index}`}
                          key={index}
                        >
                          <button
                            className="evidence-trigger"
                            onClick={() => toggleChunk(index)}
                          >
                            <div className="evidence-number">
                              S{index + 1}
                            </div>
                            <div className="evidence-title">
                              <strong>{title}</strong>
                              <span>
                                Paper ID: {chunk?.paper_id ?? "—"} · Chunk ID:{" "}
                                {chunk?.id ?? "—"}
                              </span>
                            </div>
                            {expanded ? (
                              <ChevronDown size={19} />
                            ) : (
                              <ChevronRight size={19} />
                            )}
                          </button>

                          {expanded && (
                            <div className="evidence-content">
                              {chunk?.section_name && (
                                <div className="evidence-section">
                                  <span>SECTION</span>
                                  <strong>{chunk.section_name}</strong>
                                </div>
                              )}
                              <p>
                                {chunk?.content ||
                                  "Evidence content is unavailable in the response."}
                              </p>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  <p className="empty-message">
                    No retrieved evidence available.
                  </p>
                )}
              </div>

              <div className="report-footer">
                <ShieldCheck size={17} />
                <span>
                  MediSync provides research assistance based on retrieved
                  scientific literature. Verify important findings against
                  original publications.
                </span>
              </div>
            </section>
          )}

          {/* INITIAL EMPTY STATE */}
          {!result && !loading && !error && (
            <section className="welcome-grid">
              <div className="welcome-card">
                <div className="welcome-icon blue">
                  <Search size={21} />
                </div>
                <h3>Intelligent Retrieval</h3>
                <p>
                  Find relevant scientific evidence using semantic and
                  keyword-based hybrid search.
                </p>
              </div>
              <div className="welcome-card">
                <div className="welcome-icon purple">
                  <Sparkles size={21} />
                </div>
                <h3>Evidence-grounded Answers</h3>
                <p>
                  Generate research answers using context retrieved from
                  scientific papers.
                </p>
              </div>
              <div className="welcome-card">
                <div className="welcome-icon green">
                  <ShieldCheck size={21} />
                </div>
                <h3>Validation</h3>
                <p>
                  Inspect citation integrity and scientific claim validation
                  results.
                </p>
              </div>
            </section>
          )}

          <footer className="main-footer">
            <span>© 2026 MediSync AI</span>
            <span>Built for evidence-grounded medical research</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;
